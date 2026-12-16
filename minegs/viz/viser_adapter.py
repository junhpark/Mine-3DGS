"""Draw a built ``Scene`` with Viser 1.1.x on the loopback interface (docs/PHASE8_CONTRACT.md AD-2, AD-9).

Everything that can be refused was refused by ``viz.scene.build_scene`` before this module is
imported; here viser only draws the arrays it is handed. Server: ``127.0.0.1`` only (there is no
``--host``). Point clouds are sent with ``precision="float32"`` (viser's default is float16);
splat covariances are packed as float16 by viser 1.1.x itself, which is display-only and is
written in the legend (AD-4, PHASE8 §13 #5).

The server comes from ``viz.viser_guard.new_server``, which closes what the bind alone does not
(AD-9 and the "share URL" non-goal; PO decision Phase 9 #25, 2026-12-16) before anything is drawn:
no Share button and no share tunnel, and only the page's own Origin (``http://127.0.0.1:<port>``
or ``http://localhost:<port>``) may use the websocket.

Every layer's labels and notes, the camera-role legend and the colour legend are shown in the
GUI (a person sees what ``--describe`` records); input values are filled into the label
templates only here, for display.
"""

from __future__ import annotations

import re
import socket
import time
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from minegs.core.errors import ContractError, MissingDependencyError
from minegs.viz.scene import HIGHLIGHT_COLOUR, Scene, fill
from minegs.viz.viser_guard import new_server

HOST = "127.0.0.1"
POINT_SIZE = 0.03
FRUSTUM_SCALE = 0.3
MARKER_RADIUS = 0.15
SEGMENT_THICKNESS = 3.0  # screen pixels; the 1.1.x equivalent of the base viewer's line_width=3
HIGHLIGHT_THICKNESS = 6.0
VISER_RANGE = ((1, 1, 1), (1, 2, 0))  # >=1.1.1,<1.2: the signatures the adapter was written against
PORT_WALK = 1000  # viser's own retry walk (viser/infra/_infra.py), done here so it cannot hang


def node(layer_name: str) -> str:
    """One flat scene path per layer. viser nests ``/a/b`` under ``/a`` (children inherit the
    parent's pose and visibility), so a layer named ``sections/x/interpolated`` must not become a
    child of ``sections/x``: each layer is its own top-level node."""
    return "/layer:" + layer_name.replace("/", ":")


def code(value: Any) -> str:
    """An input value shown as written: a markdown code span (viser renders raw HTML otherwise)."""
    text = str(value).replace("\n", " ")
    ticks = max((len(m) for m in re.findall(r"`+", text)), default=0) + 1
    fence = "`" * ticks
    return f"{fence} {text} {fence}"


def bindable_port(port: int) -> int:
    """The first port from ``port`` that binds on 127.0.0.1, or a refusal.

    viser walks to the next port on OSError but dies (and never signals readiness) on a port past
    65535 or after 1000 failures, which hangs the CLI. Walking here first means viser is handed a
    port that bound a moment ago, and an unusable request is refused (exit 2) instead.
    """
    if port == 0:
        return 0
    for p in range(port, min(port + PORT_WALK, 65536)):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((HOST, p))
            except OSError:
                continue
        return p
    raise ContractError(
        f"no port from {port} to {min(port + PORT_WALK, 65536) - 1} can be bound on {HOST} "
        "(taken, or privileged for this user)"
    )


@dataclass
class ServedScene:
    server: Any
    handles: dict[str, Any]
    url: str
    gui: dict[str, Any] = field(default_factory=dict)
    members: dict[str, list[Any]] = field(default_factory=dict)  # layer name -> its own handles

    def stop(self) -> None:
        self.server.stop()


def _import_viser():
    try:
        import viser
    except ImportError as e:
        raise MissingDependencyError("viser", "viz", "the web viewer") from e
    version = str(getattr(viser, "__version__", ""))
    try:
        parts = tuple(int(x) for x in version.split(".")[:3])
    except ValueError:
        parts = ()
    lo, hi = VISER_RANGE
    if not parts or not lo <= parts < hi:
        raise MissingDependencyError(
            f"viser>=1.1.1,<1.2 (found {version or 'an unknown version'})",
            "viz",
            "the web viewer",
        )
    return viser


def _segment_colours(arr: dict[str, np.ndarray]) -> np.ndarray:
    segs = arr["segments"]
    return np.broadcast_to(arr["colour"].astype(np.uint8), (*segs.shape[:2], 3)).copy()


def _info_markdown(scene: Scene) -> str:
    d = scene.description
    lines = [
        f"**dataset** {code(d.dataset['dataset_id'])} · hash {code(d.dataset['dataset_hash'][:12])}",
        f"display frame `{d.display['frame']}`, offset {d.display['offset']}; {d.display['up']}",
        f"splat covariance precision: {d.display['splat_covariance_precision']}",
        "",
        *[f"> {b}" for b in d.banners],
    ]
    if d.not_loaded:
        lines += ["", *[f"- {n}" for n in d.not_loaded]]
    if d.golden_gate:
        lines += ["", f"golden-gate sample digest: {d.golden_gate.get('sample_digest')}"]
    gg = d.verbatim.get("golden_gate")
    if gg:
        lines += ["", "**golden gate (as recorded by its report.json)**", code(gg)]
    return "\n".join(lines)


def _legend_markdown(scene: Scene) -> str:
    legend = scene.description.legend
    lines = ["**camera roles**", ""]
    colours = legend.get("colours", {})
    for role, n in legend.get("camera_roles", {}).items():
        lines.append(f"- {role}: {n} (colour {tuple(colours.get(role, ()))})")
    other = legend.get("layer_colours", {})
    if other:
        lines += ["", "**colours**", ""]
        lines += [f"- {k}: {tuple(v)}" for k, v in other.items()]
    return "\n".join(lines)


def _layer_markdown(layer) -> str:
    shown = {k: code(v) for k, v in layer.values.items()}
    lines = [
        f"**{fill(layer.name_template, shown)}** — {layer.shown} of {layer.total} shown "
        f"({layer.selection})"
    ]
    lines += [f"- {fill(t, shown)}" for t in layer.labels]
    lines += [f"- note: {fill(n, shown)}" for n in layer.notes]
    return "\n".join(lines)


def _scrub_markdown(info: dict[str, Any]) -> str:
    lines = [f"s = {info['s']:.2f} m" + (" (holdout)" if info["in_holdout"] else "")]
    for sec in info["sections"]:
        area = "none" if sec["area_m2"] is None else f"{sec['area_m2']:.3f} m²"
        lines.append(
            f"- {code(sec['layer'])} @ {sec['chainage_m']:.2f} m: valid={sec['valid']}, "
            f"empty_bins={sec['empty_bins']}, area={area} ({sec['note']})"
        )
    return "\n".join(lines)


def serve(scene: Scene, port: int = 8080, *, block: bool = False) -> ServedScene:
    """Serve ``scene`` on ``127.0.0.1:port``. With ``block`` it waits until Ctrl-C, then stops."""
    viser = _import_viser()
    server = new_server(viser, host=HOST, port=bindable_port(port))  # guarded, hardened
    server.scene.set_up_direction("+z")
    handles: dict[str, Any] = {}
    gui: dict[str, Any] = {}
    members: dict[str, list[Any]] = {}

    for layer in scene.layers:
        a = layer.arrays
        own: list[Any] = []
        if layer.kind == "points":
            h = server.scene.add_point_cloud(
                node(layer.name),
                points=a["points"],
                colors=a["colours"],
                point_size=POINT_SIZE,
                precision="float32",
            )
            handles[layer.name] = h
            own.append(h)
        elif layer.kind == "splats":
            h = server.scene.add_gaussian_splats(
                node(layer.name),
                centers=a["centers"],
                covariances=a["covariances"],
                rgbs=a["rgbs"],
                opacities=a["opacities"],
            )
            handles[layer.name] = h
            own.append(h)
        elif layer.kind == "segments":
            h = None  # nothing to draw (e.g. a band outside the centreline); still listed
            if len(a["segments"]):
                h = server.scene.add_line_segments(
                    node(layer.name),
                    points=a["segments"],
                    colors=_segment_colours(a),
                    thickness=SEGMENT_THICKNESS,
                    thickness_units="screen",
                )
                own.append(h)
            handles[layer.name] = h
        elif layer.kind == "markers":
            for i, p in enumerate(a["points"]):
                h = server.scene.add_icosphere(
                    f"{node(layer.name)}/{i}",
                    radius=MARKER_RADIUS,
                    color=tuple(int(c) for c in a["colours"][i]),
                    position=tuple(float(x) for x in p),
                )
                handles[f"{layer.name}/{i}"] = h
                own.append(h)
            handles[layer.name] = None
        elif layer.kind == "frustums":
            for i, name in enumerate(layer.meta["names"]):
                h = server.scene.add_camera_frustum(
                    f"{node(layer.name)}/{i:05d}",
                    fov=float(a["fov"][i]),
                    aspect=float(a["aspect"][i]),
                    scale=FRUSTUM_SCALE,
                    color=tuple(int(c) for c in a["colours"][i]),
                    wxyz=tuple(float(x) for x in a["wxyz"][i]),
                    position=tuple(float(x) for x in a["positions"][i]),
                )
                handles[f"{layer.name}/{name}"] = h
                own.append(h)
            handles[layer.name] = None  # the layer is the set of frustums above
        else:  # pragma: no cover - build_scene only makes the kinds above
            raise AssertionError(f"unknown layer kind {layer.kind}")
        members[layer.name] = own

    with server.gui.add_folder("info"):
        gui["info"] = server.gui.add_markdown(_info_markdown(scene))
        gui["legend"] = server.gui.add_markdown(_legend_markdown(scene))
    with server.gui.add_folder("layers"):
        for layer in scene.layers:
            box = server.gui.add_checkbox(layer.name, True)

            @box.on_update
            def _(_event, own=members[layer.name], box=box) -> None:
                for h in own:
                    h.visible = box.value

            gui[f"layer:{layer.name}"] = box
            gui[f"labels:{layer.name}"] = server.gui.add_markdown(_layer_markdown(layer))

    cams = next((L for L in scene.layers if L.kind == "frustums"), None)
    if cams is not None and cams.meta["names"]:
        with server.gui.add_folder("camera image"):
            pick = server.gui.add_dropdown("image", ["(none)", *cams.meta["names"]])
            gui["picker"] = pick

            @pick.on_update
            def _(_event) -> None:
                from PIL import Image

                for name in cams.meta["names"]:
                    handles[f"{cams.name}/{name}"].image = None
                if pick.value == "(none)":
                    if "image" in gui:
                        gui["image"].visible = False
                    return
                img = np.asarray(Image.open(scene.camera_images[pick.value]).convert("RGB"))
                handles[f"{cams.name}/{pick.value}"].image = img
                if "image" in gui:
                    gui["image"].image = img
                    gui["image"].label = pick.value
                    gui["image"].visible = True
                else:
                    gui["image"] = server.gui.add_image(img, label=pick.value)

    if scene.scrubber is not None:
        sc = scene.scrubber
        with server.gui.add_folder("chainage"):
            slider = server.gui.add_slider("s (m)", sc.s_start, sc.s_end, sc.step, sc.s_start)
            first = sc.at(sc.s_start)
            marker = server.scene.add_icosphere(
                "/scrubber_marker", radius=MARKER_RADIUS, color=(255, 255, 255),
                position=tuple(float(x) for x in first["position"]),
            )  # fmt: skip
            text = server.gui.add_markdown(_scrub_markdown(first))
            handles["scrubber"] = marker
            gui["slider"], gui["scrub_text"] = slider, text

            highlights: dict[str, Any] = {}

            def highlight(info: dict[str, Any]) -> None:
                """Emphasise each section's nearest ring (hidden when that station is invalid)."""
                for sec in info["sections"]:
                    ring = sec["ring"]
                    h = highlights.get(sec["layer"])
                    if ring is None:
                        if h is not None:
                            h.visible = False
                        continue
                    colours = np.broadcast_to(
                        np.array(HIGHLIGHT_COLOUR, np.uint8), (*ring.shape[:2], 3)
                    ).copy()
                    if h is None:
                        h = server.scene.add_line_segments(  # its own root: never under the marker
                            "/scrubber_ring:" + sec["layer"].replace("/", ":"),
                            points=ring,
                            colors=colours,
                            thickness=HIGHLIGHT_THICKNESS,
                            thickness_units="screen",
                        )
                        highlights[sec["layer"]] = h
                        handles[f"scrubber/{sec['layer']}"] = h
                    else:
                        h.points = ring
                        h.colors = colours
                        h.visible = True

            highlight(first)

            @slider.on_update
            def _(_event) -> None:
                info = sc.at(slider.value)
                marker.position = tuple(float(x) for x in info["position"])
                text.content = _scrub_markdown(info)
                highlight(info)

    url = f"http://{server.get_host()}:{server.get_port()}"
    served = ServedScene(server, handles, url, gui, members)
    if block:
        wait(served)
    return served


def wait(served: ServedScene) -> None:
    """Block until Ctrl-C, then stop the server."""
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        pass
    finally:
        served.stop()


__all__ = ["HOST", "ServedScene", "serve", "wait"]
