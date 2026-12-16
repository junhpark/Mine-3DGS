"""viser loopback guard (``minegs.viz.viser_guard``): Origin allowlist, no share, fail-closed.

PO decision Phase 9 #25 (2026-12-16); docs/PHASE8_CONTRACT.md AD-9 and §1 non-goals ("share URL").
The truth-table and fake-server tests run in the core job (no viser). The ``viz`` tests run a real
viser 1.1.x server on 127.0.0.1 and talk to it with a real websocket client.
"""

from __future__ import annotations

import base64
import contextlib
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from minegs.core.errors import ContractError, MissingDependencyError
from minegs.viz.viser_guard import (
    CLOSE_CODE,
    allowed_origins,
    harden,
    new_server,
    origin_allowed,
)

PORT = 8080

# ---------------------------------------------------------------- pure (core job)


def test_allowed_origins_are_the_servers_own_two():
    assert allowed_origins(PORT) == frozenset({"http://127.0.0.1:8080", "http://localhost:8080"})
    assert allowed_origins(1) == frozenset({"http://127.0.0.1:1", "http://localhost:1"})
    assert allowed_origins(65535) == frozenset({"http://127.0.0.1:65535", "http://localhost:65535"})
    for bad in (0, -1, 65536, True, "8080", 8080.0, None):
        with pytest.raises(ValueError, match="not a TCP port"):
            allowed_origins(bad)  # type: ignore[arg-type]


@pytest.mark.parametrize("origin", ["http://127.0.0.1:8080", "http://localhost:8080"])
def test_own_origins_are_allowed(origin):
    assert origin_allowed(origin, PORT) is True


@pytest.mark.parametrize(
    "origin",
    [
        None,
        "",
        "null",
        "http://evil.example",
        "http://attacker.example:8080",  # DNS rebinding: right port, wrong host
        "http://127.0.0.1:8081",
        "http://localhost:8081",
        "http://127.0.0.1",
        "http://localhost",
        "https://127.0.0.1:8080",
        "https://localhost:8080",
        "ws://127.0.0.1:8080",
        "file://",
        "http://127.0.0.1:8080/",
        "http://localhost:8080/",
        "http://LOCALHOST:8080",
        "HTTP://127.0.0.1:8080",
        "http://Localhost:8080",
        " http://127.0.0.1:8080",
        "http://127.0.0.1:8080 ",
        "http://127.0.0.1:08080",
        "http://localhost.:8080",
        "http://127.0.0.1.evil.example:8080",
        "http://localhost.evil.example:8080",
        "http://127.0.0.1:8080.evil.example",
        "http://evil.example/http://127.0.0.1:8080",
        "http://evil.example#http://127.0.0.1:8080",
        "http://user@127.0.0.1:8080",
        "http://127.0.0.1:8080, http://evil.example",
        "http://[::1]:8080",
        "http://0.0.0.0:8080",
        "http://127.0.0.2:8080",
        b"http://127.0.0.1:8080",
    ],
)
def test_every_other_origin_is_refused(origin):
    assert origin_allowed(origin, PORT) is False  # type: ignore[arg-type]


@pytest.mark.parametrize("port", [0, -1, 65536, True, "8080"])
def test_an_invalid_port_allows_nothing(port):
    assert origin_allowed(f"http://127.0.0.1:{port}", port) is False  # type: ignore[arg-type]


def test_the_guard_module_does_not_import_viser():
    """The pure half runs in the core job, which has no viser (and no websockets)."""
    code = (
        "import sys, minegs.viz.viser_guard; "
        "bad = [m for m in ('viser', 'websockets') if m in sys.modules]; "
        "assert not bad, bad"
    )
    root = Path(__file__).resolve().parents[1]
    res = subprocess.run(
        [sys.executable, "-c", code],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert res.returncode == 0, res.stderr


class _RecordingGui:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def configure_theme(self, *, show_share_button: bool = True) -> None:
        self.calls.append("configure_theme")


def test_a_server_without_the_private_api_is_refused_and_stopped():
    """Fail-closed: no guard means no server (exit 4), and nothing was changed first."""

    class Bare:
        stopped = False

        def stop(self) -> None:
            self.stopped = True

    bare = Bare()
    with pytest.raises(MissingDependencyError, match=r"ViserServer\._websock_server"):
        harden(bare)
    assert bare.stopped

    gui = _RecordingGui()
    partial = SimpleNamespace(
        _websock_server=SimpleNamespace(_incoming_handlers={}),
        gui=gui,
        stopped=False,
    )
    partial.stop = lambda: setattr(partial, "stopped", True)
    with pytest.raises(MissingDependencyError) as e:
        harden(partial)
    msg = str(e.value)
    for what in (
        "the ShareUrlRequest handler",
        "the ShareUrlDisconnect handler",
        "WebsockServer._client_connect_cb",
        "WebsockServer._live_connections",
        "WebsockServer._server_thread",
        "WebsockServer._handle_incoming_message",
        "ViserServer.request_share_url",
        "viser>=1.1.1,<1.2",
    ):
        assert what in msg, what
    assert partial.stopped
    assert gui.calls == []  # refused before anything was changed


def test_new_server_refuses_a_server_it_cannot_guard_before_the_listen():
    """Fail-closed at construction: viser never assigns its websocket server (a stand-in), or
    assigns one without the private API; the server is stopped and nothing is returned."""
    stopped: list[str] = []

    class NoAssign:
        def __init__(self, host="0.0.0.0", port=8080, **kw):
            self.host, self.port = host, port

        def request_share_url(self, *args, **kwargs) -> None:
            raise AssertionError("never called")

        def stop(self) -> None:
            stopped.append("server")

    with pytest.raises(MissingDependencyError, match=r"ViserServer\._websock_server"):
        new_server(SimpleNamespace(ViserServer=NoAssign), host="127.0.0.1", port=PORT)
    assert stopped == ["server"]

    class Bare(NoAssign):
        def __init__(self, host="0.0.0.0", port=8080, **kw):
            self._websock_server = SimpleNamespace(stop=lambda: stopped.append("ws"))

    with pytest.raises(MissingDependencyError, match=r"WebsockServer\._client_connect_cb"):
        new_server(SimpleNamespace(ViserServer=Bare), host="127.0.0.1", port=PORT)
    assert stopped == ["server", "ws"]  # the constructor raised: only its websocket server exists


@pytest.mark.parametrize(
    ("kw", "match"),
    [
        ({"host": "0.0.0.0", "port": PORT}, r"127\.0\.0\.1 only"),
        ({"host": "localhost", "port": PORT}, r"127\.0\.0\.1 only"),
        ({"host": "::1", "port": PORT}, r"127\.0\.0\.1 only"),
        ({"host": "127.0.0.1", "port": 80}, r"port 80: a browser sends the Origin"),
        ({"host": "127.0.0.1", "port": PORT, "share": True}, r"share URL is not available"),
        ({"host": "127.0.0.1", "port": PORT, "share": False}, r"share URL is not available"),
    ],
)
def test_new_server_refuses_before_anything_is_built(kw, match):
    """Another host (the allowlist names loopback only), port 80 (a browser omits the default
    port from the Origin, so no browser could connect) and ``share``: refused, nothing built."""
    built: list[object] = []

    class Recording:
        def __init__(self, **kwargs):
            built.append(kwargs)

    with pytest.raises(ContractError, match=match):
        new_server(SimpleNamespace(ViserServer=Recording), **kw)
    assert built == []


def test_new_server_refuses_a_viser_without_the_share_method_it_overrides():
    """The loopback class refuses a share only under the name viser's share handler calls
    (``request_share_url``); a viser whose base class lacks it is refused (exit 4) before anything
    is built, because a renamed method would reach the handler unrefused."""
    built: list[object] = []

    class NoShare:
        request_share_url = None

        def __init__(self, **kwargs):
            built.append(kwargs)

    with pytest.raises(MissingDependencyError, match=r"ViserServer\.request_share_url"):
        new_server(SimpleNamespace(ViserServer=NoShare), host="127.0.0.1", port=PORT)
    assert built == []


def test_the_origin_is_read_from_exactly_one_header():
    from minegs.viz.viser_guard import _origin

    def conn(*values: str) -> SimpleNamespace:
        headers = SimpleNamespace(get_all=lambda name: list(values) if name == "Origin" else [])
        return SimpleNamespace(request=SimpleNamespace(headers=headers))

    own = f"http://127.0.0.1:{PORT}"
    assert _origin(conn(own)) == own
    assert _origin(conn()) is None
    assert _origin(conn(own, own)) is None
    assert _origin(conn(own, "http://evil.example")) is None
    assert _origin(SimpleNamespace()) is None  # no handshake request


def test_a_refused_client_without_a_live_connection_is_not_left_open():
    """If viser ever ran the connect callbacks before recording the connection, the guard could
    not close it: it raises instead (websockets then drops the connection)."""
    import asyncio

    from minegs.viz.viser_guard import _drop, _install_origin_guard

    async def existing(conn) -> None:  # a callback registered before the guard
        raise AssertionError("ran before the guard refused")

    class Ws:
        _port = PORT
        _live_connections: dict = {}

        def __init__(self) -> None:
            self._client_connect_cb: list = [existing]

        async def _handle_incoming_message(self, client_id, message) -> None:
            pass

        def on_client_disconnect(self, cb) -> None:
            pass

    ws = Ws()
    accepted = _install_origin_guard(ws)
    assert [cb.__name__ for cb in ws._client_connect_cb] == ["origin_guard", "existing"]
    conn = SimpleNamespace(client_id=3, _handle_incoming_message=None)
    with pytest.raises(ContractError, match="no live connection"):
        asyncio.run(ws._client_connect_cb[0](conn))
    assert conn._handle_incoming_message is _drop and accepted == set()


# ---------------------------------------------------------------- real viser (viz job)


def _viser():
    import viser

    return viser


def _connect(port: int, origin: str | None):
    from websockets.sync.client import connect

    kw = {} if origin is None else {"origin": origin}
    return connect(
        f"ws://127.0.0.1:{port}",
        subprotocols=[f"viser-v{_viser().__version__}"],
        open_timeout=5,
        close_timeout=5,
        **kw,
    )


def _encode(msg) -> bytes:
    import msgspec

    return msgspec.msgpack.encode(msg.as_serializable_dict())


def _camera():
    from viser import _messages

    return _messages.ViewerCameraMessage(
        wxyz=(1.0, 0.0, 0.0, 0.0), position=(0.0, 0.0, 5.0), fov=1.0, near=0.01, far=100.0,
        image_height=480, image_width=640, look_at=(0.0, 0.0, 0.0), up_direction=(0.0, 0.0, 1.0),
    )  # fmt: skip


def _decode(raw: bytes) -> list[dict]:
    """One viser server->client window: [8B size][8B zsize][zstd msgpack]..."""
    import msgspec
    import zstandard

    size, zsize = int.from_bytes(raw[:8], "little"), int.from_bytes(raw[8:16], "little")
    inner = zstandard.ZstdDecompressor().decompress(raw[16 : 16 + zsize], max_output_size=size)
    return list(msgspec.msgpack.decode(inner)["messages"])


def _wait_for(pred, timeout: float = 5.0) -> bool:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if pred():
            return True
        time.sleep(0.02)
    return pred()


@pytest.fixture
def guarded():
    """A real viser server on 127.0.0.1 from ``new_server``, with one text input and one button."""
    from minegs.viz.viser_adapter import HOST

    server = new_server(_viser(), host=HOST, port=0, verbose=False)
    g = SimpleNamespace(server=server, port=server.get_port(), seen=[], clicks=[], registered=[])
    g.text = server.gui.add_text("value", "start")
    g.button = server.gui.add_button("run")
    g.text.on_update(lambda _e: g.seen.append(g.text.value))
    g.button.on_click(lambda _e: g.clicks.append(1))
    server.on_client_connect(lambda c: g.registered.append(c.client_id))
    yield g
    server.stop()


def _gui_messages(g, value: str) -> list:
    from viser import _messages

    return [
        _camera(),
        _messages.GuiUpdateMessage(g.text._impl.uuid, {"value": value}),
        _messages.GuiUpdateMessage(g.button._impl.uuid, {"value": True}),
    ]


def _try(port: int, origin: str | None, msgs: list) -> int | None:
    """Connect, send ``msgs``, read until the server closes; the close code (None if open)."""
    from websockets.exceptions import ConnectionClosed

    with _connect(port, origin) as ws:
        with contextlib.suppress(ConnectionClosed):
            for m in msgs:
                ws.send(_encode(m))
        with contextlib.suppress(ConnectionClosed, TimeoutError):
            while True:
                ws.recv(timeout=3)
        return ws.close_code


def _control(g, value: str) -> None:
    """Positive control: an own-origin client's value is applied (so the loop has run)."""
    from viser import _messages

    with _connect(g.port, f"http://127.0.0.1:{g.port}") as ws:
        ws.send(_encode(_camera()))
        ws.send(_encode(_messages.GuiUpdateMessage(g.text._impl.uuid, {"value": value})))
        assert _wait_for(lambda: g.text.value == value), "own-origin update was not applied"


@pytest.mark.viz
@pytest.mark.parametrize("who", ["foreign", "dns_rebind", "missing", "null", "other_port"])
def test_a_foreign_origin_is_closed_1008_and_changes_nothing(guarded, who):
    g = guarded
    origin = {
        "foreign": "http://evil.example",
        "dns_rebind": f"http://attacker.example:{g.port}",
        "missing": None,
        "null": "null",
        "other_port": f"http://127.0.0.1:{g.port + 1 if g.port < 65535 else g.port - 1}",
    }[who]
    assert _try(g.port, origin, _gui_messages(g, "set by " + who)) == CLOSE_CODE
    time.sleep(0.3)
    assert g.text.value == "start" and g.button.value is False  # no value was applied either
    _control(g, "control")
    time.sleep(0.2)
    assert "set by " + who not in g.seen and g.clicks == []
    assert g.registered == [1]  # only the control client; the refused one (id 0) never was


@pytest.mark.viz
@pytest.mark.parametrize("name", ["127.0.0.1", "localhost"])
def test_own_origins_connect_receive_and_are_handled(guarded, name):
    g = guarded
    with _connect(g.port, f"http://{name}:{g.port}") as ws:
        msgs = _decode(ws.recv(timeout=5))
        assert msgs, "an own-origin client receives the scene backlog"
        for m in _gui_messages(g, f"set from {name}"):
            ws.send(_encode(m))
        assert _wait_for(lambda: g.text.value == f"set from {name}" and g.clicks == [1])
        assert ws.close_code is None
        assert _wait_for(lambda: g.registered == [0])


@pytest.mark.viz
def test_frames_sent_before_the_close_are_not_handled(guarded):
    """A raw client pipelines its handshake and messages: viser still reads frames that arrived
    before its close, so closing alone is not enough (only admitted clients are handled)."""
    from websockets.frames import Frame, Opcode

    g = guarded
    key = base64.b64encode(os.urandom(16)).decode()
    request = (
        f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{g.port}\r\nUpgrade: websocket\r\n"
        f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
        f"Sec-WebSocket-Protocol: viser-v{_viser().__version__}\r\n"
        "Origin: http://evil.example\r\n\r\n"
    ).encode()
    frames = b"".join(
        Frame(Opcode.BINARY, _encode(m)).serialize(mask=True, extensions=[])
        for m in _gui_messages(g, "pipelined")
    )
    with socket.create_connection(("127.0.0.1", g.port), timeout=5) as s:
        s.sendall(request + frames)
        got = b""
        with contextlib.suppress(OSError):
            while chunk := s.recv(65536):
                got += chunk
    assert got.startswith(b"HTTP/1.1 101")
    assert CLOSE_CODE.to_bytes(2, "big") in got  # the close frame carries 1008
    time.sleep(0.3)
    assert g.text.value == "start" and g.button.value is False  # viser assigns before it checks
    _control(g, "control")
    time.sleep(0.2)
    assert "pipelined" not in g.seen and g.clicks == []
    assert g.registered == [1]


@pytest.mark.viz
def test_a_share_request_reaches_no_handler_and_opens_no_tunnel(guarded, monkeypatch):
    """The Share button's message from an admitted client is ignored: no handler, no tunnel."""
    import viser._viser as viser_impl
    from viser import _messages

    g = guarded
    tunnels: list[object] = []
    requests: list[object] = []
    monkeypatch.setattr(viser_impl, "ViserTunnel", lambda *a, **k: tunnels.append(a))
    g.server.request_share_url = lambda *a, **k: requests.append(a)  # would be reached by a handler
    with _connect(g.port, f"http://127.0.0.1:{g.port}") as ws:
        ws.send(_encode(_camera()))
        ws.send(_encode(_messages.ShareUrlRequest()))
        ws.send(_encode(_messages.ShareUrlDisconnect()))
        ws.send(_encode(_messages.GuiUpdateMessage(g.text._impl.uuid, {"value": "after"})))
        assert _wait_for(lambda: g.text.value == "after")
    time.sleep(0.3)  # the share handlers ran on viser's thread pool, if they ran at all
    assert requests == [] and tunnels == []
    names = {cls.__name__ for cls in g.server._websock_server._incoming_handlers}
    assert not names & {"ShareUrlRequest", "ShareUrlDisconnect"}


class _FakeTunnel:
    """Stands in for viser's ``ViserTunnel``: connects at once, records what happens to it."""

    def __init__(self, events: list[str], *args: object, **kwargs: object) -> None:
        self.events, self.closed = events, False
        events.append("created")

    def get_status(self) -> str:
        return "closed" if self.closed else "connected"

    def get_url(self) -> str:
        return "https://share.invalid/x"

    def on_disconnect(self, cb):
        return cb

    def on_connect(self, cb):
        cb(5)
        return cb

    def close(self) -> None:
        self.closed = True
        self.events.append("closed")


@pytest.mark.viz
def test_new_server_is_guarded_from_its_first_listen(monkeypatch):
    """Between the constructor's listen and ``harden``: a foreign client is already refused, and
    a share request (here from the page's own origin) reaches the class-level refusal, so no
    tunnel is ever built (viser's handler looks ``request_share_url`` up when it runs)."""
    import viser._viser as viser_impl
    from minegs.viz import viser_guard
    from minegs.viz.viser_adapter import HOST
    from viser import _messages

    events: list[str] = []
    monkeypatch.setattr(viser_impl, "ViserTunnel", lambda *a, **k: _FakeTunnel(events, *a))
    refused: list[int] = []
    refuse = viser_guard._refuse_share

    def recording_refusal(*a: object, **k: object) -> None:
        refused.append(1)
        refuse()

    monkeypatch.setattr(viser_guard, "_refuse_share", recording_refusal)
    window: dict[str, object] = {}
    real_harden = viser_guard.harden

    def harden_later(server) -> None:
        port = server.get_port()
        registered: list[int] = []
        server.on_client_connect(lambda c: registered.append(c.client_id))
        window["foreign"] = _try(port, "http://evil.example", [_camera()])
        with _connect(port, f"http://127.0.0.1:{port}") as own:
            own.send(_encode(_camera()))
            own.send(_encode(_messages.ShareUrlRequest()))
            window["refused"] = _wait_for(lambda: refused == [1])
            window["registered"] = _wait_for(lambda: registered == [1])
        window["handlers"] = {c.__name__ for c in server._websock_server._incoming_handlers}
        real_harden(server)

    monkeypatch.setattr(viser_guard, "harden", harden_later)
    server = viser_guard.new_server(_viser(), host=HOST, port=0, verbose=False)
    try:
        assert "ShareUrlRequest" in window["handlers"]  # the request really was before harden
        assert window["foreign"] == CLOSE_CODE
        assert window["registered"] is True  # only the own-origin client (id 1) registered
        assert window["refused"] is True and events == []
        with pytest.raises(ContractError):
            type(server).request_share_url(server)
        assert server in viser_guard._HARDENED
    finally:
        server.stop()


@pytest.mark.viz
def test_harden_refuses_and_stops_a_server_new_server_did_not_build(monkeypatch):
    """A plain server listened unguarded: a foreign client is connected and has the backlog, a
    share tunnel is open, and a share request may be waiting in viser's thread pool holding the
    original ``request_share_url`` (``pending``; it would open a tunnel after ``harden``
    returned, even after the stop: viser's ``stop`` does not cancel queued jobs). ``harden``
    cannot make that loopback-only, so it refuses and stops the server: the tunnel open at that
    time and both clients are closed and the port no longer accepts. Nothing was changed first."""
    import viser._viser as viser_impl
    from minegs.viz import viser_guard
    from minegs.viz.viser_adapter import HOST
    from websockets.exceptions import ConnectionClosed

    events: list[str] = []
    monkeypatch.setattr(viser_impl, "ViserTunnel", lambda *a, **k: _FakeTunnel(events, *a))
    server = _viser().ViserServer(host=HOST, port=0, verbose=False)
    try:
        port = server.get_port()
        ws_server = server._websock_server
        theme_before = server.gui.configure_theme
        assert server.request_share_url(verbose=False) == "https://share.invalid/x"
        pending = server.request_share_url  # what viser's ShareUrlRequest handler submits
        with (
            _connect(port, "http://evil.example") as foreign,
            _connect(port, f"http://localhost:{port}") as own,
        ):
            assert _wait_for(lambda: len(ws_server._live_connections) == 2)
            assert _decode(foreign.recv(timeout=5)), "the plain server sent it the backlog"
            with pytest.raises(ContractError, match=r"not built by .*new_server"):
                harden(server)
            for client in (foreign, own):
                with contextlib.suppress(ConnectionClosed, TimeoutError):
                    while True:
                        client.recv(timeout=5)
                assert client.close_code is not None
        assert events == ["created", "closed"]  # the stop closed the tunnel
        with pytest.raises(OSError):  # stopped: the port no longer accepts
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
        assert pending.__func__ is viser_impl.ViserServer.request_share_url
        assert server.gui.configure_theme == theme_before  # refused before the theme
        assert {"ShareUrlRequest", "ShareUrlDisconnect"} <= {
            c.__name__ for c in ws_server._incoming_handlers
        }
        assert not viser_guard._guarded(ws_server) and server not in viser_guard._HARDENED
    finally:
        with contextlib.suppress(Exception):
            server.stop()


@pytest.mark.viz
def test_request_share_url_refuses_on_a_hardened_server(guarded, monkeypatch):
    import viser._viser as viser_impl

    tunnels: list[object] = []
    monkeypatch.setattr(viser_impl, "ViserTunnel", lambda *a, **k: tunnels.append(a))
    with pytest.raises(ContractError, match=r"127\.0\.0\.1 only"):
        guarded.server.request_share_url()
    assert tunnels == []


@pytest.mark.viz
def test_the_theme_sent_hides_the_share_button_and_nothing_else(guarded):
    """configure_theme's other defaults are the client's own defaults (viser 1.1.1
    ``client/src/ControlPanel/GuiState.ts`` cleanGuiState.theme), so only the button changes,
    except that ``show_logo=True`` also overrides the client's ``?hideViserLogo`` URL parameter."""
    g = guarded
    with _connect(g.port, f"http://127.0.0.1:{g.port}") as ws:
        themes = [
            m for m in _decode(ws.recv(timeout=5)) if m["type"] == "ThemeConfigurationMessage"
        ]
    assert len(themes) == 1
    theme = {k: v for k, v in themes[0].items() if k != "type"}
    assert theme == {
        "titlebar_content": None,
        "control_layout": "floating",
        "control_width": "medium",
        "show_logo": True,
        "show_share_button": False,
        "dark_mode": False,
        "colors": None,
    }


@pytest.mark.viz
def test_a_later_configure_theme_keeps_the_share_button_hidden(guarded):
    g = guarded
    g.server.gui.configure_theme(dark_mode=True, show_share_button=True)
    with _connect(g.port, f"http://127.0.0.1:{g.port}") as ws:
        themes = [
            m for m in _decode(ws.recv(timeout=5)) if m["type"] == "ThemeConfigurationMessage"
        ]
    assert themes[-1]["dark_mode"] is True and themes[-1]["show_share_button"] is False


@pytest.mark.viz
def test_a_second_harden_is_a_no_op(guarded):
    """Not a refusal (the share handlers are already gone), and no second guard."""
    harden(guarded.server)
    cbs = guarded.server._websock_server._client_connect_cb
    assert [cb.__name__ for cb in cbs].count("origin_guard") == 1 and cbs[
        0
    ].__name__ == "origin_guard"
    _control(guarded, "still serving")


@pytest.mark.viz
def test_the_private_api_the_guard_relies_on_is_there():
    """viser>=1.1.1,<1.2 (``VISER_RANGE``): each attribute exists; without any one of them
    ``harden`` refuses (exit 4), changes nothing and stops the server."""
    import inspect

    import viser
    from minegs.viz import viser_guard
    from minegs.viz.viser_adapter import HOST, VISER_RANGE
    from viser.infra import _infra

    assert VISER_RANGE == ((1, 1, 1), (1, 2, 0))
    # the per-client override relies on both handlers sharing this coroutine
    assert issubclass(_infra.WebsockClientConnection, _infra.WebsockMessageHandler)
    assert inspect.iscoroutinefunction(_infra.WebsockMessageHandler._handle_incoming_message)

    server = viser.ViserServer(host=HOST, port=0, verbose=False)
    try:
        assert viser_guard._missing_private_api(server) == []
    finally:
        server.stop()

    # new_server's hook runs when viser assigns ``_websock_server``, which must be before start()
    server = viser.ViserServer(host=HOST, port=0, verbose=False)
    try:
        with pytest.raises(MissingDependencyError, match="already listens"):
            viser_guard._guard_before_listen(server._websock_server)
        with pytest.raises(OSError):  # stopped: the port no longer accepts
            socket.create_connection(("127.0.0.1", server.get_port()), timeout=1).close()
    finally:
        with contextlib.suppress(Exception):
            server.stop()

    for attr in ("_client_connect_cb", "_live_connections", "_incoming_handlers"):
        server = viser.ViserServer(host=HOST, port=0, verbose=False)
        ws_server = server._websock_server
        saved = getattr(ws_server, attr)
        setattr(ws_server, attr, None)
        with pytest.raises(MissingDependencyError, match=attr):
            harden(server)
        setattr(ws_server, attr, saved)
        names = {cls.__name__ for cls in ws_server._incoming_handlers}
        assert "ShareUrlRequest" in names  # nothing was removed before the refusal
        with pytest.raises(OSError):  # stopped: the port no longer accepts
            socket.create_connection(("127.0.0.1", server.get_port()), timeout=1).close()


@pytest.mark.viz
def test_a_configure_theme_without_show_share_button_is_refused():
    """The button can only be hidden through that parameter: without it, exit 4. The message
    names the installed viser and the version the guard was tested with."""
    import importlib.metadata

    from minegs.viz.viser_adapter import HOST

    server = _viser().ViserServer(host=HOST, port=0, verbose=False)
    calls: list[dict] = []
    server.gui.configure_theme = lambda **kw: calls.append(kw)
    with pytest.raises(MissingDependencyError) as e:
        harden(server)
    msg = str(e.value)
    assert "GuiApi.configure_theme(show_share_button=)" in msg
    assert f"found viser {importlib.metadata.version('viser')}" in msg
    assert "pip install viser==1.1.1" in msg
    assert calls == []
    names = {cls.__name__ for cls in server._websock_server._incoming_handlers}
    assert "ShareUrlRequest" in names  # nothing was removed before the refusal
    with pytest.raises(OSError):  # stopped: the port no longer accepts
        socket.create_connection(("127.0.0.1", server.get_port()), timeout=1).close()


@pytest.mark.viz
def test_new_server_stops_the_server_when_the_constructor_raises_after_listening():
    from minegs.viz.viser_adapter import HOST

    class Failing(_viser().ViserServer):
        def __init__(self, **kw):
            super().__init__(**kw)
            raise RuntimeError("late constructor failure")

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    with pytest.raises(RuntimeError, match="late constructor failure"):
        new_server(SimpleNamespace(ViserServer=Failing), host=HOST, port=port, verbose=False)
    with pytest.raises(OSError):  # stopped: the port no longer accepts
        socket.create_connection(("127.0.0.1", port), timeout=1).close()


@pytest.mark.viz
def test_two_origin_headers_are_not_admitted(guarded):
    """RFC 6454 §7.3: one Origin. websockets refuses the handshake itself (400); the guard's own
    rule (``_origin``: exactly one header) is the second line, tested in the core job."""
    g = guarded
    key = base64.b64encode(os.urandom(16)).decode()
    own = f"http://127.0.0.1:{g.port}"
    request = (
        f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{g.port}\r\nUpgrade: websocket\r\n"
        f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
        f"Sec-WebSocket-Protocol: viser-v{_viser().__version__}\r\n"
        f"Origin: {own}\r\nOrigin: {own}\r\n\r\n"
    ).encode()
    with socket.create_connection(("127.0.0.1", g.port), timeout=5) as s:
        s.sendall(request)
        got = b""
        with contextlib.suppress(OSError):
            while chunk := s.recv(65536):
                got += chunk
    assert got.startswith(b"HTTP/1.1 ") and not got.startswith(b"HTTP/1.1 101")
    _control(g, "control")
    # the refused handshake never reached viser (connect callbacks run on viser's thread pool)
    assert _wait_for(lambda: g.registered == [0])


# ---------------------------------------------------------------- the measured viewer (serve)

DRAWN = (
    "PointCloudMessage",
    "GaussianSplatsMessage",
    "LineSegmentsMessage",
    "IcosphereMessage",
    "CameraFrustumMessage",
    "GuiFolderMessage",
    "GuiMarkdownMessage",
    "GuiCheckboxMessage",
)


def test_serve_builds_its_server_with_the_guard_before_drawing_anything(synthetic, monkeypatch):
    """With the recording stand-in: ``serve`` gets its server from ``new_server``, and no call
    came before it."""
    from minegs.viz.scene import build_scene

    from phase8_scene import install_recording_viser

    rec = install_recording_viser(monkeypatch)
    from minegs.viz.viser_adapter import serve

    serve(build_scene(synthetic.dataset_dir, max_points=200), port=8150)
    assert rec.hardened == [(rec.servers[0], 0)]
    assert rec.calls  # and then the scene was drawn


@pytest.fixture
def measured(synthetic):
    """The Phase 8 measured viewer on a small synthetic scene, as ``viz view`` serves it."""
    from minegs.viz.scene import build_scene
    from minegs.viz.viser_adapter import serve

    scene = build_scene(synthetic.dataset_dir, max_points=200)
    served = serve(scene, port=0)
    yield scene, served
    served.stop()


def _backlog(port: int) -> list[str]:
    """The message types an own-origin client is sent on connect, in order."""
    types: list[str] = []
    with _connect(port, f"http://127.0.0.1:{port}") as ws:
        while "ReplayDoneMessage" not in types:
            types += [m["type"] for m in _decode(ws.recv(timeout=5))]
    return types


@pytest.mark.viz
def test_the_measured_viewer_is_hardened_before_anything_is_drawn(measured, monkeypatch):
    import viser._viser as viser_impl
    from minegs.viz import viser_guard

    _, served = measured
    server = served.server
    ws_server = server._websock_server
    assert type(server).__name__ == "LoopbackViserServer"  # built by new_server
    assert viser_guard._guarded(ws_server) and server in viser_guard._HARDENED
    assert not {c.__name__ for c in ws_server._incoming_handlers} & {
        "ShareUrlRequest",
        "ShareUrlDisconnect",
    }
    assert ws_server._client_connect_cb[0].__name__ == "origin_guard"
    tunnels: list[object] = []
    monkeypatch.setattr(viser_impl, "ViserTunnel", lambda *a, **k: tunnels.append(a))
    with pytest.raises(ContractError):
        server.request_share_url()
    with pytest.raises(ContractError):
        type(server).request_share_url(server)
    assert tunnels == []
    types = _backlog(server.get_port())
    assert types.count("ThemeConfigurationMessage") == 1
    first_drawn = min(types.index(t) for t in DRAWN if t in types)
    assert types.index("ThemeConfigurationMessage") < first_drawn


@pytest.mark.viz
@pytest.mark.parametrize("who", ["foreign", "dns_rebind", "missing"])
def test_a_foreign_page_cannot_touch_the_measured_viewer(measured, who):
    """A layer checkbox, the chainage slider and the camera picker keep their values."""
    from viser import _messages

    scene, served = measured
    port = served.server.get_port()
    origin = {
        "foreign": "http://evil.example",
        "dns_rebind": f"http://attacker.example:{port}",
        "missing": None,
    }[who]
    box, slider, pick = served.gui["layer:init"], served.gui["slider"], served.gui["picker"]
    s0 = slider.value
    name = scene.layer("cameras").meta["names"][1]
    attack = [
        _camera(),
        _messages.GuiUpdateMessage(box._impl.uuid, {"value": False}),
        _messages.GuiUpdateMessage(slider._impl.uuid, {"value": scene.scrubber.s_end}),
        _messages.GuiUpdateMessage(pick._impl.uuid, {"value": name}),
    ]
    assert _try(port, origin, attack) == CLOSE_CODE
    own = served.gui["layer:cameras"]  # positive control: the page's own origin is handled
    with _connect(port, f"http://localhost:{port}") as ws:
        ws.send(_encode(_camera()))
        ws.send(_encode(_messages.GuiUpdateMessage(own._impl.uuid, {"value": False})))
        assert _wait_for(lambda: own.value is False)
    time.sleep(0.2)
    assert box.value is True and all(h.visible for h in served.members["init"])
    assert slider.value == s0 and pick.value == "(none)"
    assert served.handles[f"cameras/{name}"].image is None
