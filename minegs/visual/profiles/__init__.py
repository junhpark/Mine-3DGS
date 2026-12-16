"""Visual-path training profiles and data factors (docs/PHASE9_CONTRACT.md §5.7, §5.3 6, #4).

Two profiles, ``preview`` and ``full``. They live here and not in ``minegs/train/profiles/``, so
the measurement path's ``train run --profile`` never finds them, and ``load_visual_profile``
accepts only these two names (no YAML path: the visual commands take no profile of the user's
own). Their values are upstream gsplat's (``examples/simple_trainer.py`` v1.5.3) and the
repository's adapter rule; ``profile_sources`` names the source of each one, and refuses a value
it has no source for. There is no number of minegs' own.

``data_factor`` is not a profile value: it depends on the kind of input (#4), so the YAML files
have no ``data_factor`` key and the loaded ``Profile`` keeps its default 1 until the visual path
sets it to ``resolve_data_factor(kind, --data-factor)``. ``GsplatBackend.build_command`` reads
``profile.data_factor`` for both the trainer argv and the expected ``cfg.yml``, so it must be set
on the profile object before the command is built.
"""

from __future__ import annotations

from importlib import resources
from types import MappingProxyType

from minegs.core.errors import ContractError
from minegs.train.profiles import Profile

VISUAL_PROFILES: tuple[str, ...] = ("preview", "full")

#: Allowed ``--data-factor`` values per input kind (§5.7 table, #4); the first is the default.
DATA_FACTORS: MappingProxyType[str, tuple[int, ...]] = MappingProxyType(
    {"video360": (1,), "video": (4, 2), "image_set": (4, 2)}
)
#: The value the CLI and the launcher pick when none is given (§5.7).
DEFAULT_DATA_FACTOR: MappingProxyType[str, int] = MappingProxyType(
    {kind: allowed[0] for kind, allowed in DATA_FACTORS.items()}
)

#: The ``backend_args`` both profiles carry, exactly (§5.7).
VISUAL_BACKEND_ARGS: MappingProxyType[str, object] = MappingProxyType(
    {
        "strategy": "default",
        "normalize_world_space": False,
        "save_ply": True,
        "ply_steps": [7000, 30000],
    }
)

_TRAINER = "gsplat:examples/simple_trainer.py"
_PRESET_SOURCE = f"{_TRAINER}:1206-1212 (preset default)"
_MAX_STEPS_SOURCES: MappingProxyType[int, tuple[str, ...]] = MappingProxyType(
    {
        7000: (
            f"{_TRAINER}:82,84,88 (max_steps 7000: upstream's first eval, save and ply step)",
            "gsplat:docs/source/tests/eval.rst:7-20 (max_steps 7000: gsplat-7k)",
        ),
        30000: (f"{_TRAINER}:80 (max_steps 30000: upstream default)",),
    }
)
_DATA_FACTOR_SOURCES: MappingProxyType[int, str] = MappingProxyType(
    {
        4: f"{_TRAINER}:57 (data_factor 4: upstream default)",
        2: "gsplat:examples/benchmarks/basic.sh:1-12 (data_factor 2: upstream benchmark value)",
        1: "PO decision #4, docs/PHASE9_CONTRACT.md §5.7 (data_factor 1: no downscale)",
    }
)
_FIXED_SOURCES = (
    "minegs/train/backends/gsplat.py:428 (normalize_world_space false: adapter rule, AD-4)",
    f"{_TRAINER}:86,88 (save_ply true, ply_steps 7000 30000: upstream default steps)",
    f"{_TRAINER}:61,77,99-101,118-119 (sh_degree, test_every, packed, steps_scaler: "
    "upstream defaults)",
)


def load_visual_profile(name: str) -> Profile:
    """A fresh ``Profile`` for ``preview`` or ``full`` (``data_factor`` still the default 1).

    Any other name, a YAML path included, is refused: the visual commands accept only these two.
    """
    if name not in VISUAL_PROFILES:
        raise ContractError(
            f"unknown visual profile {name!r} (one of: {', '.join(VISUAL_PROFILES)}; "
            "docs/PHASE9_CONTRACT.md §5.7)"
        )
    with resources.as_file(resources.files(__package__) / f"{name}.yaml") as f:
        profile = Profile.load(f)
    if profile.name != name:
        raise ContractError(f"visual profile file {name}.yaml names itself {profile.name!r}")
    return profile


def resolve_data_factor(kind: str, requested: int | None) -> int:
    """The ``data_factor`` for ``kind``: ``requested`` if the kind allows it, else refused.

    ``None`` gives the kind's default (video360 1; video and image_set 4). A value outside the
    kind's set (§5.7: video360 {1}; video, image_set {4, 2}) is a ``ContractError``.
    """
    if kind not in DATA_FACTORS:
        raise ContractError(f"unknown kind {kind!r} (one of: {', '.join(DATA_FACTORS)})")
    allowed = DATA_FACTORS[kind]
    if requested is None:
        return DEFAULT_DATA_FACTOR[kind]
    if isinstance(requested, bool) or not isinstance(requested, int):
        raise ContractError(f"--data-factor must be an integer, got {requested!r}")
    if requested not in allowed:
        raise ContractError(
            f"--data-factor {requested} is not allowed for kind {kind} (allowed: "
            f"{', '.join(str(v) for v in allowed)}; docs/PHASE9_CONTRACT.md §5.7); nothing "
            "was written"
        )
    return requested


def profile_sources(profile: Profile, data_factor: int) -> list[str]:
    """``trainer.profile.sources``: where each value of this training comes from (§4.2, §5.7).

    One entry per value: the upstream line (or the repository rule, or the PO decision for
    ``data_factor`` 1), followed by the value it is the source of. A profile that is not one of
    the two visual profiles as shipped, or a ``data_factor`` without a source, is refused: a
    value with no recorded source would be a number of minegs' own.
    """
    if profile.name not in VISUAL_PROFILES:
        raise ContractError(f"{profile.name!r} is not a visual profile")
    if dict(profile.backend_args) != dict(VISUAL_BACKEND_ARGS) or profile.requests:
        raise ContractError(
            f"visual profile {profile.name!r} has backend_args or requests other than the "
            "shipped ones; their sources are not recorded"
        )
    steps = _MAX_STEPS_SOURCES.get(profile.max_steps)
    if steps is None:
        raise ContractError(f"max_steps {profile.max_steps} has no recorded upstream source")
    if (
        isinstance(data_factor, bool)
        or not isinstance(data_factor, int)
        or data_factor not in _DATA_FACTOR_SOURCES
    ):
        raise ContractError(f"data_factor {data_factor!r} has no recorded source")
    return [
        _PRESET_SOURCE,
        *steps,
        _DATA_FACTOR_SOURCES[data_factor],
        *_FIXED_SOURCES,
    ]


__all__ = [
    "DATA_FACTORS",
    "DEFAULT_DATA_FACTOR",
    "VISUAL_BACKEND_ARGS",
    "VISUAL_PROFILES",
    "load_visual_profile",
    "profile_sources",
    "resolve_data_factor",
]
