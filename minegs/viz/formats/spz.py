"""SPZ (Gaussian splat) writer and reader, versions 4 (native, zstd) and 3 (legacy, gzip).

Layout and encodings follow the reference implementation (github.com/nianticlabs/spz,
``src/cc/load-spz.cc`` read at commit ``d5abdee``; docs/PHASE8_CONTRACT.md §5.4.4):

* version 4: a 32-byte little-endian header (magic ``0x5053474E``, version, numPoints,
  shDegree, fractionalBits, flags, numStreams, tocByteOffset = 32, 12 reserved zero bytes), a
  TOC of ``numStreams`` x (u64 compressed, u64 uncompressed) sizes, then one independent zstd
  frame per stream. No extension zone.
* version 3: a 16-byte header (magic, version, numPoints, shDegree, fractionalBits, flags,
  reserved) followed directly by the same streams, the whole file gzip-compressed.

Streams, in order: positions (N*9), alphas (N), colours (N*3), scales (N*3), rotations (N*4),
SH (N*dim*3, absent for degree 0). Both versions carry byte-identical streams.

* position: 24-bit two's complement of ``round(x * 4096)``; outside ``[-2**23, 2**23 - 1]`` the
  reference wraps silently, so this writer refuses (nothing is dropped or rescaled).
* alpha ``toUint8(sigmoid(a) * 255)``; colour ``toUint8(dc * 38.25 + 127.5)``; scale
  ``toUint8((s + 10) * 16)``; rotation "smallest three"; SH ``round(x*128)+128`` bucketed by 8
  (degree 1) or 16 (higher), coefficient-major and channel-inner.

Arithmetic is float32 as in the C reference; rounding is C ``std::round`` (half away from
zero), not numpy's half-to-even. Coordinates are written as given: nothing converts axes.
"""

from __future__ import annotations

import gzip
import struct
import zlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from minegs.core.errors import ContractError, MissingDependencyError

MAGIC = 0x5053474E  # bytes on disk: 4E 47 53 50
VERSIONS = (4, 3)
FRACTIONAL_BITS = 12
COLOR_SCALE = 0.15
FLAG_ANTIALIASED = 0x1
FLAG_HAS_EXTENSIONS = 0x2
SH_DIM = {0: 0, 1: 3, 2: 8, 3: 15}
SH1_BUCKET = 8  # 5 bits
SH_REST_BUCKET = 16  # 4 bits
MAX_COMPRESSION_RATIO = 1024  # reference kMaxCompressionRatio
MIN_BYTES_PER_POINT = 9  # reference kMinBytesPerPoint
ZSTD_LEVEL = (
    3  # zstandard 0.26's ZstdCompressor() default, passed explicitly so it is what we record
)
STREAMS = ("positions", "alphas", "colors", "scales", "rotations", "sh")

_V4 = struct.Struct("<IIIBBBBI12s")
_V3 = struct.Struct("<IIIBBBB")
_TOC = struct.Struct("<QQ")
_F32 = np.float32
_SQRT1_2 = np.float32(0.707106781186547524401)
_MASK9 = (1 << 9) - 1
_LO, _HI = -(1 << 23), (1 << 23) - 1


def _round_away(x) -> np.ndarray:
    """C ``std::round``: halves go away from zero (exact for float32 inputs)."""
    x = np.asarray(x, dtype=np.float64)
    return np.sign(x) * np.floor(np.abs(x) + 0.5)


def _to_u8(x) -> tuple[np.ndarray, int]:
    r = _round_away(x)
    return np.clip(r, 0, 255).astype(np.uint8), int(np.sum((r < 0) | (r > 255)))


@dataclass
class SpzCloud:
    """Gaussians as stored by a run: logit opacity, log scale, raw SH; activations not applied."""

    positions: np.ndarray  # (N, 3)
    rotations_xyzw: np.ndarray  # (N, 4)
    log_scales: np.ndarray  # (N, 3)
    logit_alphas: np.ndarray  # (N,)
    dc: np.ndarray  # (N, 3)
    sh: np.ndarray | None = None  # (N, dim, 3) coefficient-major, channel-inner
    antialiased: bool = False

    def __len__(self) -> int:
        return len(self.positions)

    @property
    def sh_degree(self) -> int:
        if self.sh is None or np.shape(self.sh)[1] == 0:
            return 0
        return {v: k for k, v in SH_DIM.items()}[int(np.shape(self.sh)[1])]


@dataclass
class SpzInfo:
    version: int
    num_points: int
    sh_degree: int
    fractional_bits: int
    flags: int
    streams: dict[str, int] = field(default_factory=dict)  # name -> uncompressed size
    clamped: dict[str, int] = field(default_factory=dict)
    zstd_level: int | None = None


def positions_out_of_range(positions: np.ndarray) -> int:
    """How many Gaussians have a coordinate that does not fit 24-bit fixed point at 12 bits."""
    fixed = _round_away(np.asarray(positions, _F32) * _F32(1 << FRACTIONAL_BITS))
    return int(np.sum(np.any((fixed < _LO) | (fixed > _HI), axis=1)))


def _positions(p: np.ndarray) -> np.ndarray:
    fixed = _round_away(np.asarray(p, _F32) * _F32(1 << FRACTIONAL_BITS))
    bad = np.any((fixed < _LO) | (fixed > _HI), axis=1)
    if bad.any():
        raise ContractError(
            f"{int(bad.sum())} Gaussian(s) lie beyond ±2048 m of the LOCAL_METRIC origin, outside "
            "SPZ's 24-bit fixed point at 12 fractional bits (the reference writer would wrap "
            "them); nothing was written. .ply and .splat can carry them (PHASE8 §13 #4)"
        )
    v = fixed.astype(np.int64).reshape(-1) & 0xFFFFFF
    out = np.empty((v.size, 3), np.uint8)
    out[:, 0], out[:, 1], out[:, 2] = v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF
    return out.reshape(-1)


def _rotations(q_xyzw: np.ndarray) -> np.ndarray:
    q = np.asarray(q_xyzw, _F32)
    q = q / np.sqrt(np.sum(q * q, axis=1, keepdims=True, dtype=_F32))
    largest = np.argmax(np.abs(q), axis=1)  # the first maximum, as the reference loop picks
    negate = q[np.arange(len(q)), largest] < 0
    comp = largest.astype(np.uint64)
    for i in range(4):
        keep = largest != i
        negbit = ((q[:, i] < 0) ^ negate).astype(np.uint64)
        # (uint32_t)(float(511) * (|q_i| / sqrt1_2) + 0.5f): float32, then a truncating cast
        mag = (_F32(_MASK9) * (np.abs(q[:, i]) / _SQRT1_2) + _F32(0.5)).astype(np.uint64)
        comp = np.where(keep, (comp << np.uint64(10)) | (negbit << np.uint64(9)) | mag, comp)
    comp &= np.uint64(0xFFFFFFFF)
    out = np.empty((len(q), 4), np.uint8)
    for k in range(4):
        out[:, k] = ((comp >> np.uint64(8 * k)) & np.uint64(0xFF)).astype(np.uint8)
    return out.reshape(-1)


def _sh(x: np.ndarray, bucket: int) -> tuple[np.ndarray, int]:
    raw = (_round_away(np.asarray(x, _F32) * _F32(128.0)) + 128.0).astype(np.int64)
    q = np.trunc((raw + bucket // 2) / bucket).astype(np.int64) * bucket  # C integer division
    return np.clip(q, 0, 255).astype(np.uint8), int(np.sum((q < 0) | (q > 255)))


def encode_streams(cloud: SpzCloud) -> tuple[list[tuple[str, bytes]], dict[str, int]]:
    """The uncompressed streams (identical for versions 3 and 4) and per-attribute clamp counts."""
    n = len(cloud)
    if n == 0:
        raise ContractError("an SPZ file needs at least one Gaussian")
    if n > np.iinfo(np.int32).max:
        raise ContractError(f"{n} Gaussians exceed the SPZ point count limit")
    clamped: dict[str, int] = {}
    alpha = _F32(1.0) / (_F32(1.0) + np.exp(-np.asarray(cloud.logit_alphas, _F32)))
    a_u8, clamped["alpha"] = _to_u8(alpha * _F32(255.0))
    clamped["alpha_at_0_or_255"] = int(np.sum((a_u8 == 0) | (a_u8 == 255)))
    colour = np.asarray(cloud.dc, _F32) * (_F32(COLOR_SCALE) * _F32(255.0)) + _F32(0.5) * _F32(
        255.0
    )
    c_u8, clamped["colour"] = _to_u8(colour)
    s_u8, clamped["scale"] = _to_u8((np.asarray(cloud.log_scales, _F32) + _F32(10.0)) * _F32(16.0))
    streams = [
        ("positions", _positions(cloud.positions).tobytes()),
        ("alphas", a_u8.tobytes()),
        ("colors", c_u8.reshape(-1).tobytes()),
        ("scales", s_u8.reshape(-1).tobytes()),
        ("rotations", _rotations(cloud.rotations_xyzw).tobytes()),
    ]
    if cloud.sh_degree > 0:
        sh = np.asarray(cloud.sh, _F32)
        q = np.empty(sh.shape, np.uint8)
        q[:, :3, :], c1 = _sh(sh[:, :3, :], SH1_BUCKET)
        c2 = 0
        if sh.shape[1] > 3:
            q[:, 3:, :], c2 = _sh(sh[:, 3:, :], SH_REST_BUCKET)
        clamped["sh"] = c1 + c2
        streams.append(("sh", q.reshape(-1).tobytes()))
    return streams, clamped


def require_zstandard():
    try:
        import zstandard
    except ImportError as e:
        raise MissingDependencyError("zstandard", "export", "SPZ version 4 (zstd streams)") from e
    return zstandard


def encode(cloud: SpzCloud, version: int = 4) -> tuple[bytes, SpzInfo]:
    """The file bytes for ``version`` 4 (zstd) or 3 (gzip, standard library only)."""
    if version not in VERSIONS:
        raise ContractError(f"SPZ version {version}: this writer emits 4 or 3")
    streams, clamped = encode_streams(cloud)
    flags = FLAG_ANTIALIASED if cloud.antialiased else 0
    deg, n = cloud.sh_degree, len(cloud)
    info = SpzInfo(
        version, n, deg, FRACTIONAL_BITS, flags, {k: len(b) for k, b in streams}, clamped
    )
    if version == 3:
        head = _V3.pack(MAGIC, 3, n, deg, FRACTIONAL_BITS, flags, 0)
        # mtime=0: the same Gaussians give the same file (its sha256 is reproducible)
        return gzip.compress(head + b"".join(b for _, b in streams), compresslevel=9, mtime=0), info
    zstandard = require_zstandard()
    cctx = zstandard.ZstdCompressor(level=ZSTD_LEVEL)
    info.zstd_level = ZSTD_LEVEL
    frames = [cctx.compress(b) for _, b in streams]
    head = _V4.pack(MAGIC, 4, n, deg, FRACTIONAL_BITS, flags, len(frames), _V4.size, bytes(12))
    toc = b"".join(_TOC.pack(len(f), len(b)) for f, (_, b) in zip(frames, streams, strict=True))
    return head + toc + b"".join(frames), info


def write(path: str | Path, cloud: SpzCloud, version: int = 4) -> SpzInfo:
    data, info = encode(cloud, version)
    Path(path).write_bytes(data)
    return info


# ---------------------------------------------------------------- reader


def _expected_sizes(n: int, deg: int) -> list[int]:
    sizes = [n * 9, n, n * 3, n * 3, n * 4]
    if SH_DIM[deg]:
        sizes.append(n * SH_DIM[deg] * 3)
    return sizes


def _read_v4(data: bytes, where: str) -> tuple[list[bytes], tuple]:
    size = len(data)
    if size < _V4.size:
        raise ContractError(f"{where}: shorter than the 32-byte SPZ header")
    _magic, version, n, deg, bits, flags, nstreams, tbo, reserved = _V4.unpack_from(data)
    if version != 4:
        raise ContractError(f"{where}: an NGSP header with version {version}; only 4 is NGSP here")
    if (
        n == 0
        or n > np.iinfo(np.int32).max
        or n > size * MAX_COMPRESSION_RATIO // MIN_BYTES_PER_POINT
    ):
        raise ContractError(
            f"{where}: numPoints {n} is 0 or exceeds what {size} bytes can hold "
            f"(reference bound size*{MAX_COMPRESSION_RATIO}/{MIN_BYTES_PER_POINT})"
        )
    if reserved != bytes(12):
        raise ContractError(f"{where}: reserved header bytes are not zero")
    if flags & FLAG_HAS_EXTENSIONS:
        raise ContractError(f"{where}: carries an extension zone, which this reader refuses")
    if deg not in SH_DIM:
        raise ContractError(f"{where}: SH degree {deg} is above 3")
    if bits != FRACTIONAL_BITS:
        raise ContractError(f"{where}: fractionalBits {bits}; this reader decodes 12 only")
    if tbo < _V4.size or tbo + nstreams * _TOC.size > size:
        raise ContractError(f"{where}: TOC at {tbo} ({nstreams} streams) is not inside the file")
    want = _expected_sizes(n, deg)
    if nstreams != len(want):
        raise ContractError(f"{where}: {nstreams} streams; SH degree {deg} needs {len(want)}")
    zstandard = require_zstandard()
    dctx = zstandard.ZstdDecompressor()
    off = tbo + nstreams * _TOC.size
    streams = []
    for i in range(nstreams):
        csize, usize = _TOC.unpack_from(data, tbo + i * _TOC.size)
        if csize > size - off:
            raise ContractError(f"{where}: stream {STREAMS[i]} runs past the end of the file")
        if usize != want[i]:
            raise ContractError(
                f"{where}: stream {STREAMS[i]} declares {usize} bytes; {n} Gaussians need {want[i]}"
            )
        try:
            # one frame per stream, ending exactly at its TOC size (ZSTD_decompress semantics):
            # trailing garbage or a second frame inside compressedSize is refused, not ignored
            raw = dctx.decompress(
                data[off : off + csize], max_output_size=usize, allow_extra_data=False
            )
        except zstandard.ZstdError as e:
            raise ContractError(f"{where}: stream {STREAMS[i]} is not a zstd frame ({e})") from e
        if len(raw) != usize:
            raise ContractError(f"{where}: stream {STREAMS[i]} decompresses to {len(raw)} bytes")
        streams.append(raw)
        off += csize
    if off != size:
        raise ContractError(f"{where}: {size - off} trailing byte(s) after the last stream")
    return streams, (4, n, deg, bits, flags)


def _read_v3(data: bytes, where: str) -> tuple[list[bytes], tuple]:
    try:
        raw = gzip.decompress(data)
    except (OSError, EOFError, zlib.error) as e:
        raise ContractError(f"{where}: not a readable gzip stream ({e})") from e
    if len(raw) < _V3.size:
        raise ContractError(f"{where}: shorter than the 16-byte legacy SPZ header")
    magic, version, n, deg, bits, flags, _reserved = _V3.unpack_from(raw)
    if magic != MAGIC:
        raise ContractError(f"{where}: gzip content is not SPZ (magic {magic:#x})")
    if version != 3:
        raise ContractError(f"{where}: legacy SPZ version {version}; only 3 is read here")
    if n == 0 or n > (len(raw) - _V3.size) // MIN_BYTES_PER_POINT:
        raise ContractError(f"{where}: numPoints {n} is 0 or exceeds the stream")
    if deg not in SH_DIM:
        raise ContractError(f"{where}: SH degree {deg} is above 3")
    if flags & FLAG_HAS_EXTENSIONS:
        raise ContractError(f"{where}: carries extensions, which this reader refuses")
    if bits != FRACTIONAL_BITS:
        raise ContractError(f"{where}: fractionalBits {bits}; this reader decodes 12 only")
    want = _expected_sizes(n, deg)
    if len(raw) != _V3.size + sum(want):
        raise ContractError(
            f"{where}: {len(raw)} bytes; {n} Gaussians of SH degree {deg} need {_V3.size + sum(want)}"
        )
    off = np.cumsum([_V3.size, *want])
    return [raw[off[i] : off[i + 1]] for i in range(len(want))], (3, n, deg, bits, flags)


def read(path: str | Path) -> tuple[SpzCloud, SpzInfo, list[bytes]]:
    """Decode a file; returns the cloud, its header facts and the uncompressed streams."""
    path = Path(path)
    data = path.read_bytes()
    if len(data) >= 4 and struct.unpack_from("<I", data)[0] == MAGIC:
        streams, (version, n, deg, bits, flags) = _read_v4(data, str(path))
    elif data[:2] == b"\x1f\x8b":
        streams, (version, n, deg, bits, flags) = _read_v3(data, str(path))
    else:
        raise ContractError(f"{path}: not an SPZ file (neither NGSP magic nor gzip)")
    pos, alp, col, sca, rot = (np.frombuffer(s, np.uint8) for s in streams[:5])
    t = pos.reshape(-1, 3).astype(np.int64)
    v = t[:, 0] | (t[:, 1] << 8) | (t[:, 2] << 16)
    v = np.where(v & 0x800000, v - (1 << 24), v)
    p = alp.astype(np.float64) / 255.0
    with np.errstate(divide="ignore"):
        logit = np.log(p / (1.0 - p))
    r = rot.reshape(n, 4).astype(np.uint64)
    comp = (
        r[:, 0]
        | (r[:, 1] << np.uint64(8))
        | (r[:, 2] << np.uint64(16))
        | (r[:, 3] << np.uint64(24))
    )
    largest = (comp >> np.uint64(30)).astype(np.int64)
    q = np.zeros((n, 4))
    sumsq = np.zeros(n)
    for i in range(3, -1, -1):
        here = largest != i
        mag = (comp & np.uint64(_MASK9)).astype(np.float64)
        val = float(_SQRT1_2) * mag / _MASK9
        val = np.where(((comp >> np.uint64(9)) & np.uint64(1)).astype(bool), -val, val)
        q[:, i] = np.where(here, val, 0.0)
        sumsq += np.where(here, val * val, 0.0)
        comp = np.where(here, comp >> np.uint64(10), comp)
    q[np.arange(n), largest] = np.sqrt(np.maximum(0.0, 1.0 - sumsq))
    dim = SH_DIM[deg]
    sh = None
    if dim:
        sh = (
            np.frombuffer(streams[5], np.uint8).reshape(n, dim, 3).astype(np.float64) - 128.0
        ) / 128.0
    cloud = SpzCloud(
        positions=(v.astype(np.float64) / (1 << bits)).reshape(n, 3),
        rotations_xyzw=q,
        log_scales=sca.reshape(n, 3).astype(np.float64) / 16.0 - 10.0,
        logit_alphas=logit,
        dc=(col.reshape(n, 3).astype(np.float64) / 255.0 - 0.5) / COLOR_SCALE,
        sh=sh,
        antialiased=bool(flags & FLAG_ANTIALIASED),
    )
    info = SpzInfo(
        version, n, deg, bits, flags, {STREAMS[i]: len(s) for i, s in enumerate(streams)}
    )
    return cloud, info, streams


__all__ = [
    "FLAG_ANTIALIASED",
    "FLAG_HAS_EXTENSIONS",
    "FRACTIONAL_BITS",
    "MAGIC",
    "SH_DIM",
    "SpzCloud",
    "SpzInfo",
    "encode",
    "encode_streams",
    "positions_out_of_range",
    "read",
    "require_zstandard",
    "write",
]
