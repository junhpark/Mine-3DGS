"""Close viser 1.1.x's share and cross-origin holes (docs/PHASE8_CONTRACT.md AD-9, §12.2).

A ``127.0.0.1`` bind alone leaves two ways out of "loopback only" in viser 1.1.1:

* **share.** The server registers a ``ShareUrlRequest`` handler unconditionally and the default UI
  shows a Share button; pressing it makes the server open a public tunnel (``share.viser.studio``).
  A share URL is a Phase 8 non-goal.
* **Origin.** websockets checks no ``Origin`` and viser passes none, so any web page open in the
  user's browser can connect to ``ws://127.0.0.1:<port>``, press GUI buttons and change values.

``new_server`` is the only way to get a guarded server. It builds one with both closed from its
first listen: its class refuses ``request_share_url`` (viser's share handler looks that method up
when it runs), and the Origin guard is installed on viser's websocket server when viser assigns it,
before ``start()`` listens. Only websocket clients whose ``Origin`` is this server's own
``http://127.0.0.1:<port>`` or ``http://localhost:<port>`` are admitted; anything else, including
no ``Origin``, is closed with 1008 and its messages are not handled. Then it calls ``harden``,
which hides the Share button (also on later ``configure_theme`` calls) and removes the share
handlers.

``harden`` refuses, and stops, a server that ``new_server`` did not build. Such a server listened
unguarded from its constructor on: a client that connected before ``harden`` has already received
the backlog, and a share request it sent may still wait in viser's thread pool, holding the
original ``request_share_url``, and open a tunnel after ``harden`` returned, even after the server
was stopped (viser's ``stop`` does not cancel queued jobs). Every hook relies on
viser private attributes (``VISER_RANGE`` in ``viz/viser_adapter.py`` pins the version); when one
is missing the server is stopped and refused before the theme or the share handlers are touched
(fail-closed).

``allowed_origins`` and ``origin_allowed`` are pure, and importing this module does not import
viser.
"""

from __future__ import annotations

import contextlib
import functools
import importlib.metadata
import inspect
import weakref
from typing import Any

from minegs.core.errors import ContractError, MissingDependencyError

LOOPBACK_HOST = "127.0.0.1"
LOOPBACK_NAMES = (LOOPBACK_HOST, "localhost")
SHARE_MESSAGES = ("ShareUrlRequest", "ShareUrlDisconnect")
CLOSE_CODE = 1008  # RFC 6455 policy violation
CLOSE_REASON = "origin not allowed"
REQUIRED = "viser>=1.1.1,<1.2 with the private API the loopback guard was written against"
TESTED = "viser==1.1.1"  # the version the guard's tests ran against

_BUILT: weakref.WeakSet[Any] = weakref.WeakSet()  # the servers new_server built
_HARDENED: weakref.WeakSet[Any] = weakref.WeakSet()
#: viser's websocket server -> the ids of the clients its Origin guard admitted
_GUARDS: weakref.WeakKeyDictionary[Any, set[int]] = weakref.WeakKeyDictionary()


def allowed_origins(port: int) -> frozenset[str]:
    """The only ``Origin`` values a client of the server on ``port`` may send."""
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError(f"not a TCP port: {port!r}")
    return frozenset(f"http://{name}:{port}" for name in LOOPBACK_NAMES)


def origin_allowed(origin: str | None, port: int) -> bool:
    """Exact match against ``allowed_origins(port)``; anything else (``None``, ``"null"``, another
    host, port or scheme, a trailing slash, other letter case) is not allowed."""
    if not isinstance(origin, str):
        return False
    try:
        return origin in allowed_origins(port)
    except ValueError:
        return False


def _refused(missing: list[str]) -> MissingDependencyError:
    try:
        found = importlib.metadata.version("viser")  # the installed one; viser is not imported
    except importlib.metadata.PackageNotFoundError:
        found = "not installed"
    return MissingDependencyError(
        f"{REQUIRED} (found viser {found}, missing: {', '.join(missing)}; "
        f"the guard was tested with {TESTED}: pip install {TESTED})",
        "viz",
        "the web viewer",
    )


def _missing_ws_api(ws: Any) -> list[str]:
    """Every viser 1.1.1 ``WebsockServer`` attribute the Origin guard relies on that ``ws`` lacks."""
    missing: list[str] = []
    for attr, kind in (("_client_connect_cb", list), ("_live_connections", dict), ("_port", int)):
        if not isinstance(getattr(ws, attr, None), kind):
            missing.append(f"WebsockServer.{attr}")
    if not hasattr(ws, "_server_thread"):
        missing.append("WebsockServer._server_thread")
    if not inspect.iscoroutinefunction(getattr(ws, "_handle_incoming_message", None)):
        missing.append("WebsockServer._handle_incoming_message")
    if not callable(getattr(ws, "on_client_disconnect", None)):
        missing.append("WebsockServer.on_client_disconnect")
    return missing


def _missing_private_api(server: Any) -> list[str]:
    """Every viser 1.1.1 attribute ``harden`` relies on that this server does not have."""
    ws = getattr(server, "_websock_server", None)
    if ws is None:
        return ["ViserServer._websock_server"]
    missing = _missing_ws_api(ws)
    handlers = getattr(ws, "_incoming_handlers", None)
    if not isinstance(handlers, dict):
        missing.append("WebsockServer._incoming_handlers")
    else:
        names = [getattr(cls, "__name__", None) for cls in handlers]
        missing += [f"the {n} handler" for n in SHARE_MESSAGES if names.count(n) != 1]
    if not callable(getattr(ws, "unregister_handler", None)):
        missing.append("WebsockServer.unregister_handler")
    for attr in ("request_share_url", "get_port", "stop"):
        if not callable(getattr(server, attr, None)):
            missing.append(f"ViserServer.{attr}")
    theme = getattr(getattr(server, "gui", None), "configure_theme", None)
    if not callable(theme) or "show_share_button" not in inspect.signature(theme).parameters:
        missing.append("GuiApi.configure_theme(show_share_button=)")
    return missing


def _origin(connection: Any) -> str | None:
    """The single ``Origin`` header of a websocket handshake, else ``None``."""
    try:
        values = connection.request.headers.get_all("Origin")
    except AttributeError:
        return None
    return values[0] if len(values) == 1 else None


def _refuse_share(*_args: object, **_kwargs: object) -> None:
    raise ContractError(
        "a share URL is not available: the viewer serves 127.0.0.1 only "
        "(docs/PHASE8_CONTRACT.md AD-9)"
    )


async def _drop(_client_id: int, _message: object) -> None:
    """Message handler of a refused client: nothing it sent is handled."""


def _guarded(ws: Any) -> bool:
    try:
        return ws in _GUARDS
    except TypeError:  # not weak-referenceable (None, a stand-in)
        return False


def _install_origin_guard(ws: Any) -> set[int]:
    """Admit only own-origin websocket clients of ``ws``; return the admitted ids (one guard per
    ``ws``). The port is read when a client connects: before ``start()`` it is the requested one."""
    if _guarded(ws):
        return _GUARDS[ws]
    accepted: set[int] = set()
    handle = ws._handle_incoming_message

    # Only admitted clients have their messages handled: a refused client's frames that arrived
    # before its close are still read by viser's consumer.
    async def only_admitted(client_id: int, message: object) -> None:
        if client_id in accepted:
            await handle(client_id, message)

    async def origin_guard(conn: Any) -> None:
        live = ws._live_connections.get(conn.client_id)
        if origin_allowed(_origin(live), ws._port):
            accepted.add(conn.client_id)
            return
        conn._handle_incoming_message = _drop  # its per-client handlers (camera) never run
        if live is None:  # nothing to close: raising makes websockets drop the connection
            raise ContractError(f"websocket client {conn.client_id} has no live connection")
        await live.close(CLOSE_CODE, CLOSE_REASON)

    ws._handle_incoming_message = only_admitted
    ws.on_client_disconnect(lambda conn: accepted.discard(conn.client_id))
    # first, as a new list, before start(): every connection runs it before viser's callbacks
    ws._client_connect_cb = [origin_guard, *ws._client_connect_cb]
    _GUARDS[ws] = accepted
    return accepted


def _guard_before_listen(ws: Any) -> None:
    """Called while viser assigns its websocket server, before ``start()`` listens."""
    missing = _missing_ws_api(ws)
    if not missing and ws._server_thread is not None:
        missing = ["WebsockServer assigned before start() (it already listens)"]
    if missing:
        with contextlib.suppress(Exception):
            ws.stop()
        raise _refused(missing)
    _install_origin_guard(ws)


@functools.cache
def _loopback_class(base: type) -> type:
    class LoopbackViserServer(base):  # type: ignore[valid-type, misc]
        """A ``ViserServer`` that cannot share and admits only its own Origin from the first
        listen (``new_server``)."""

        def __setattr__(self, name: str, value: Any) -> None:
            if name == "_websock_server":
                _guard_before_listen(value)
            super().__setattr__(name, value)

        def request_share_url(self, *args: object, **kwargs: object) -> None:
            _refuse_share()

    return LoopbackViserServer


def new_server(viser: Any, *, host: str, port: int, **kwargs: Any) -> Any:
    """``viser.ViserServer(host=host, port=port, **kwargs)``, guarded from its first listen and
    hardened, with nothing added yet: the only way to get a guarded server.

    Refused before anything listens (``ContractError``): a host other than ``127.0.0.1``; port 80,
    because a browser sends the Origin of a page on port 80 without the port, so no browser could
    connect; and ``share``. When the guard cannot be installed, or the constructor raises after
    viser assigned its websocket server, the server is stopped; a missing private attribute
    (including a base ``request_share_url``, checked before anything is built) is
    ``MissingDependencyError`` (exit 4)."""
    if host != LOOPBACK_HOST:
        raise ContractError(f"the viewer serves {LOOPBACK_HOST} only, not {host!r} (AD-9)")
    if port == 80:
        raise ContractError(
            "port 80: a browser sends the Origin of a page on port 80 without the port, which the "
            "viewer's Origin check does not accept; use another port"
        )
    if "share" in kwargs:
        _refuse_share()
    if not callable(getattr(viser.ViserServer, "request_share_url", None)):
        # the class below can refuse a share only under the name viser's share handler calls
        raise _refused(["ViserServer.request_share_url (the method viser's share handler calls)"])
    cls = _loopback_class(viser.ViserServer)
    server = cls.__new__(cls)
    try:
        server.__init__(host=host, port=port, **kwargs)
    except BaseException:
        if "_websock_server" in vars(server):  # it may already listen
            with contextlib.suppress(Exception):
                server.stop()
        raise
    if not _guarded(getattr(server, "_websock_server", None)):
        with contextlib.suppress(Exception):
            server.stop()
        raise _refused(["ViserServer._websock_server (assigned before start())"])
    _BUILT.add(server)
    harden(server)
    return server


def harden(server: Any) -> None:
    """The last step of ``new_server``; a second call on the same server does nothing.

    Any other server is refused (``ContractError``), and so is one without a private attribute the
    guard relies on (``MissingDependencyError``, exit 4); either way it has been stopped.
    """
    if server in _HARDENED:
        return
    try:
        _harden(server)
    except BaseException:
        with contextlib.suppress(Exception):
            server.stop()
        raise


def _harden(server: Any) -> None:
    missing = _missing_private_api(server)
    if missing:
        raise _refused(missing)
    if server not in _BUILT:
        raise ContractError(
            "this viser server was not built by minegs.viz.viser_guard.new_server: it listened "
            "without the Origin guard and the share refusal, which harden cannot add afterwards"
        )
    ws = server._websock_server

    # (1) no Share button on screen, now and after any later configure_theme call
    theme = server.gui.configure_theme

    @functools.wraps(theme)
    def configure_theme(**kwargs: Any) -> None:
        theme(**{**kwargs, "show_share_button": False})

    server.gui.configure_theme = configure_theme
    configure_theme()

    # (2) no share handlers (the class already refuses request_share_url)
    for cls in [c for c in ws._incoming_handlers if c.__name__ in SHARE_MESSAGES]:
        ws.unregister_handler(cls)
    _HARDENED.add(server)


__all__ = ["CLOSE_CODE", "allowed_origins", "harden", "new_server", "origin_allowed"]
