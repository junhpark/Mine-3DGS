"""Draw a built ``Scene`` with Viser 1.1.x on the loopback interface (docs/PHASE8_CONTRACT.md AD-2, AD-9).

Everything that can be refused was refused by ``viz.scene.build_scene`` before this module is
imported; here viser only draws the arrays it is handed. Server: ``127.0.0.1`` only (there is no
``--host``). Point clouds are sent with ``precision="float32"`` (viser's default is float16);
splat covariances are packed as float16 by viser 1.1.x itself, which is display-only and is
written in the legend (AD-4, PHASE8 §13 #5).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from minegs.core.errors import MissingDependencyError
from minegs.viz.scene import Scene

HOST = "127.0.0.1"
POINT_SIZE = 0.03
FRUSTUM_SCALE = 0.3
MARKER_RADIUS = 0.15
SEGMENT_THICKNESS = 3.0  # screen pixels; the 1.1.x equivalent of the base viewer's line_width=3


@dataclass
class ServedScene:
    server: Any
    handles: dict[str, Any]
    url: str
    gui: dict[str, Any] = field(default_factory=dict)

    def stop(self) -> None:
        self.server.stop()


def _import_viser():
    try:
        import viser
    except ImportError as e:
        raise MissingDependencyError("viser", "viz", "the web viewer") from e
    return viser


def _segment_colours(arr: dict[str, np.ndarray]) -> np.ndarray:
    segs = arr["segments"]
    return np.broadcast_to(arr["colour"].astype(np.uint8), (*segs.shape[:2], 3)).copy()


def _info_markdown(scene: Scene) -> str:
    d = scene.description
    lines = [
        f"**dataset** `{d.dataset['dataset_id']}` · hash `{d.dataset['dataset_hash'][:12]}`",
        f"display frame `{d.display['frame']}`, offset {d.display['offset']}; {d.display['up']}",
        f"splat covariance precision: {d.display['splat_covariance_precision']}",
        "",
        *[f"> {b}" for b in d.banners],
        "",
        "| layer | shown | of |",
        "|---|---|---|",
        *[f"| {L['name']} | {L['shown']} | {L['total']} |" for L in d.layers],
    ]
    if d.not_loaded:
        lines += ["", *[f"- {n}" for n in d.not_loaded]]
    gg = d.verbatim.get("golden_gate")
    if gg:
        lines += ["", "**golden gate (as recorded by its report.json)**", f"`{gg}`"]
    return "\n".join(lines)


def _scrub_markdown(info: dict[str, Any]) -> str:
    lines = [f"s = {info['s']:.2f} m" + (" (holdout)" if info["in_holdout"] else "")]
    for sec in info["sections"]:
        area = "none" if sec["area_m2"] is None else f"{sec['area_m2']:.3f} m²"
        lines.append(
            f"- {sec['layer']} @ {sec['chainage_m']:.2f} m: valid={sec['valid']}, "
            f"empty_bins={sec['empty_bins']}, area={area} ({sec['note']})"
        )
    return "\n".join(lines)


def serve(scene: Scene, port: int = 8080, *, block: bool = False) -> ServedScene:
    """Serve ``scene`` on ``127.0.0.1:port``. With ``block`` it waits until Ctrl-C, then stops."""
    viser = _import_viser()
    server = viser.ViserServer(host=HOST, port=port)
    server.scene.set_up_direction("+z")
    handles: dict[str, Any] = {}
    gui: dict[str, Any] = {}

    for layer in scene.layers:
        a = layer.arrays
        if layer.kind == "points":
            handles[layer.name] = server.scene.add_point_cloud(
                f"/{layer.name}",
                points=a["points"],
                colors=a["colours"],
                point_size=POINT_SIZE,
                precision="float32",
            )
        elif layer.kind == "splats":
            handles[layer.name] = server.scene.add_gaussian_splats(
                f"/{layer.name}",
                centers=a["centers"],
                covariances=a["covariances"],
                rgbs=a["rgbs"],
                opacities=a["opacities"],
            )
        elif layer.kind == "segments":
            if not len(a["segments"]):
                continue
            handles[layer.name] = server.scene.add_line_segments(
                f"/{layer.name}",
                points=a["segments"],
                colors=_segment_colours(a),
                thickness=SEGMENT_THICKNESS,
                thickness_units="screen",
            )
        elif layer.kind == "markers":
            for i, p in enumerate(a["points"]):
                handles[f"{layer.name}/{i}"] = server.scene.add_icosphere(
                    f"/{layer.name}/{i}",
                    radius=MARKER_RADIUS,
                    color=tuple(int(c) for c in a["colours"][i]),
                    position=tuple(float(x) for x in p),
                )
        elif layer.kind == "frustums":
            names = layer.meta["names"]
            for i, name in enumerate(names):
                handles[f"{layer.name}/{name}"] = server.scene.add_camera_frustum(
                    f"/{layer.name}/{i:05d}",
                    fov=float(a["fov"][i]),
                    aspect=float(a["aspect"][i]),
                    scale=FRUSTUM_SCALE,
                    color=tuple(int(c) for c in a["colours"][i]),
                    wxyz=tuple(float(x) for x in a["wxyz"][i]),
                    position=tuple(float(x) for x in a["positions"][i]),
                )
            handles[layer.name] = None  # the layer is the set of frustums above
        else:  # pragma: no cover - build_scene only makes the kinds above
            raise AssertionError(f"unknown layer kind {layer.kind}")

    with server.gui.add_folder("info"):
        gui["info"] = server.gui.add_markdown(_info_markdown(scene))
    with server.gui.add_folder("layers"):
        for layer in scene.layers:
            box = server.gui.add_checkbox(layer.name, True)
            members = [
                h
                for k, h in handles.items()
                if h is not None and (k == layer.name or k.startswith(layer.name + "/"))
            ]

            @box.on_update
            def _(_event, members=members, box=box) -> None:
                for h in members:
                    h.visible = box.value

            gui[f"layer:{layer.name}"] = box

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
                    return
                img = np.asarray(Image.open(scene.camera_images[pick.value]).convert("RGB"))
                handles[f"{cams.name}/{pick.value}"].image = img
                if "image" in gui:
                    gui["image"].image = img
                else:
                    gui["image"] = server.gui.add_image(img, label=pick.value)

    if scene.scrubber is not None:
        sc = scene.scrubber
        with server.gui.add_folder("chainage"):
            slider = server.gui.add_slider("s (m)", sc.s_start, sc.s_end, sc.step, sc.s_start)
            first = sc.at(sc.s_start)
            marker = server.scene.add_icosphere(
                "/scrubber", radius=MARKER_RADIUS, color=(255, 255, 255),
                position=tuple(float(x) for x in first["position"]),
            )  # fmt: skip
            text = server.gui.add_markdown(_scrub_markdown(first))
            handles["scrubber"] = marker
            gui["slider"], gui["scrub_text"] = slider, text

            @slider.on_update
            def _(_event) -> None:
                info = sc.at(slider.value)
                marker.position = tuple(float(x) for x in info["position"])
                text.content = _scrub_markdown(info)

    url = f"http://{server.get_host()}:{server.get_port()}"
    served = ServedScene(server, handles, url, gui)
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
