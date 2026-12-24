"""The door for other devices at home (decision 0377): while the household has it on, listen on this computer's home addresses, speak TLS there with Python's own `ssl`, and pass each connection to a second Waitress on 127.0.0.1 whose requests are all marked as coming from another device."""
from __future__ import annotations

import asyncio
import errno
import logging
import os
import re
import socket
import ssl
import threading
import time
from pathlib import Path

from waitress import create_server

from dashboard.core import tls, tls_devices

log = logging.getLogger("dashboard.door")
MARK = "dashboard.other_device"  # set in the WSGI environment by the server below; no header can set or remove it
HERE = "127.0.0.1"
HANDSHAKE_SECONDS = 15
HEAD_SECONDS = 5
IDLE_SECONDS = 120
LOOK_AGAIN_SECONDS = 30  # how often the addresses, the networks and the certificate's end are looked at
MOST_CONNECTIONS, MOST_EACH = 60, 16
MOST_HEAD = 8192
MOST_BODY = 16 * 1024 * 1024  # a bank file is the largest thing a page takes
# Waitress would put a large page or upload in a temporary file, where encrypted records must never be (decision 0376).
IN_MEMORY = {"inbuf_overflow": 256 * 1024 * 1024, "outbuf_overflow": 256 * 1024 * 1024}
FIRST_LINE = re.compile(rb"^(GET|HEAD) (/[!-~]*) HTTP/1\.[01]\r\n")
HOST_LINE = re.compile(rb"\r\nhost:[ \t]*([A-Za-z0-9.-]{1,253})(?::[0-9]{1,5})?[ \t]*\r\n", re.IGNORECASE)


def tls_settings(serving: tls.Serving) -> ssl.SSLContext:
    """Python's own server settings: TLS 1.2 at least, 1.3 wherever the device can, and its current list of ciphers."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.options |= ssl.OP_NO_COMPRESSION | getattr(ssl, "OP_NO_RENEGOTIATION", 0)
    context.set_alpn_protocols(["http/1.1"])
    context.load_cert_chain(serving.file)
    return context


def marked(app):
    """The app as the second server runs it: every request says it came from another device, over TLS."""
    def run(environ, start_response):
        environ[MARK] = True
        return app(environ, start_response)
    return run


class Door:
    """Opens, shuts and keeps right the listeners for other devices. `look` compares what is open with what the
    household said yes to and changes only the difference; pages call it after a change and it runs by itself too."""

    def __init__(self, app, data_dir: Path, addresses=tls.home_addresses) -> None:
        self.app, self.data_dir, self._addresses = app, Path(data_dir), addresses
        self.port: int | None = None
        self.names: tuple[str, ...] = ()
        self.open: list[str] = []  # the addresses answered on now, the main one first
        self.problem: str | None = None
        self._lock = threading.RLock()
        self._listeners: dict[str, tuple[socket.socket, object]] = {}
        self._settings: ssl.SSLContext | None = None
        self._certificate: tuple = ()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._inner = None
        self._stop = threading.Event()
        self._peers: dict[str, int] = {}
        self._talking: set[asyncio.Task] = set()

    # ----- used by the program and its pages ------------------------------------------------------------------

    def start(self) -> None:
        """Open now if the household has it on, and keep looking every half minute until `stop`."""
        self.look()
        threading.Thread(target=self._keep_looking, daemon=True).start()

    def _keep_looking(self) -> None:
        while not self._stop.wait(LOOK_AGAIN_SECONDS):
            self.look()

    def where(self) -> dict:
        """What tls_devices.where says for this computer's addresses now. While it is off they are not even looked up:
        asking for them can be slow on some networks, and a household that never uses this never waits for it."""
        return tls_devices.where(self.data_dir, self._addresses() if tls_devices.read(self.data_dir)["on"] else [])

    def addresses_now(self) -> list[str]:
        """This computer's home addresses now."""
        return self._addresses()

    def look(self) -> None:
        with self._lock:
            if self._stop.is_set():
                return
            try:
                self._match(self.where()["open"])
            except Exception as error:  # noqa: BLE001 - other devices wait outside; this computer's own pages go on
                log.error("The door for other devices could not be opened (%s)", type(error).__name__)
                self._shut()
                self.problem = "failed"

    def stop(self) -> None:
        self._stop.set()
        with self._lock:
            self._shut()
            loop, self._loop = self._loop, None
            if loop is not None:
                try:
                    asyncio.run_coroutine_threadsafe(self._last_goodbyes(), loop).result(3)
                except TimeoutError:
                    pass  # a device that does not answer a goodbye does not hold up closing
                loop.call_soon_threadsafe(loop.stop)
                self._thread.join(5)
                if not loop.is_running():
                    loop.close()
            inner, self._inner = self._inner, None
            if inner is not None:
                inner.close()
                inner.task_dispatcher.shutdown(timeout=2)

    async def _last_goodbyes(self) -> None:
        if self._talking:
            await asyncio.wait(set(self._talking), timeout=2)

    # ----- opening and shutting -------------------------------------------------------------------------------

    def _match(self, wanted: list[str]) -> None:
        self.problem = None
        if not wanted:
            self._shut()
            return
        serving = tls.serving(self.data_dir, wanted)
        if serving is None:
            self._shut()
            self.problem = "certificate"
            return
        stamp = (serving.names, serving.file.stat().st_mtime_ns)
        if stamp != self._certificate:
            self._settings, self._certificate = tls_settings(serving), stamp  # for each connection from now on
        self.names = serving.names
        self._run()
        for address in [a for a in self._listeners if a not in wanted]:
            self._unlisten(address)
        for address in wanted:
            if address not in self._listeners:
                self._listen(address)
        self.open = [a for a in wanted if a in self._listeners]
        if not self.open and not self.problem:
            self.problem = "port"

    def _run(self) -> None:
        """Start the second Waitress and the thread that carries connections, the first time they are needed."""
        if self._inner is None:
            self._inner = create_server(marked(self.app), host=HERE, port=0, threads=4, url_scheme="https",
                                        max_request_body_size=MOST_BODY, **IN_MEMORY)
            threading.Thread(target=self._run_inner, args=(self._inner,), daemon=True).start()
        if self._loop is None:
            # The selector loop on every system: Windows' own default loop cannot look at a first byte without taking it.
            self._loop = asyncio.SelectorEventLoop()
            self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
            self._thread.start()

    def _run_inner(self, inner) -> None:
        try:
            inner.run()
        except (OSError, ValueError):
            if not self._stop.is_set():  # closing its socket ends the loop with an error on some systems
                log.exception("The server for other devices stopped")

    def _listen(self, address: str) -> None:
        known = self.port or tls_devices.read(self.data_dir)["port"]
        ports = [known] if known else range(tls_devices.FIRST_PORT, tls_devices.FIRST_PORT + tls_devices.PORTS)
        for port in ports:
            listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            try:
                if os.name == "nt":
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                else:
                    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                listener.bind((address, port))
                listener.listen(32)
                listener.setblocking(False)
            except OSError as error:
                listener.close()
                if error.errno in (errno.EADDRINUSE, errno.EACCES):
                    continue  # another program has this port
                return  # the address went away a moment ago; the next look sees that
            task = asyncio.run_coroutine_threadsafe(self._welcome(listener), self._loop)
            self._listeners[address] = (listener, task)
            self.port = port
            tls_devices.keep_port(self.data_dir, port)
            log.info("Other devices at home can connect")
            return

    def _unlisten(self, address: str) -> None:
        listener, task = self._listeners.pop(address)
        task.cancel()

        def close():
            self._loop.remove_reader(listener)
            listener.close()
        self._on_loop(close)

    def _shut(self) -> None:
        if self._listeners:
            for address in list(self._listeners):
                self._unlisten(address)
            self._on_loop(lambda: [task.cancel() for task in list(self._talking)])
            log.info("Other devices at home cannot connect now")
        self.open, self.names, self.port = [], (), None

    def _on_loop(self, call) -> None:
        """Run something on the loop's own thread and wait for it."""
        async def run():
            call()
        asyncio.run_coroutine_threadsafe(run(), self._loop).result(5)

    # ----- one connection at a time, on the loop's thread -------------------------------------------------------

    async def _welcome(self, listener: socket.socket) -> None:
        loop = asyncio.get_running_loop()
        while True:
            try:
                sock, peer = await loop.sock_accept(listener)
            except OSError:
                if listener.fileno() < 0:
                    return
                await asyncio.sleep(0.5)  # such as too many open files: wait instead of spinning
                continue
            who = peer[0]
            if not tls.at_home(who) or len(self._talking) >= MOST_CONNECTIONS or self._peers.get(who, 0) >= MOST_EACH:
                sock.close()
                continue
            self._peers[who] = self._peers.get(who, 0) + 1
            task = loop.create_task(self._talk(sock))
            self._talking.add(task)
            task.add_done_callback(lambda done, who=who: self._goodbye(done, who))

    def _goodbye(self, task: asyncio.Task, who: str) -> None:
        self._talking.discard(task)
        left = self._peers.get(who, 1) - 1
        if left > 0:
            self._peers[who] = left
        else:
            self._peers.pop(who, None)
        if not task.cancelled() and task.exception() is not None:
            log.warning("A connection from another device ended early (%s)", type(task.exception()).__name__)

    async def _talk(self, sock: socket.socket) -> None:
        """A TLS hello starts with the byte 22; anything else on this port is a plain address typed without https."""
        try:
            sock.setblocking(False)
            async with asyncio.timeout(HEAD_SECONDS):
                first = await self._first_byte(sock)
            if first == b"\x16":
                await self._pass_on(sock)
            elif first:
                await self._plain(sock)
        except (OSError, TimeoutError, ssl.SSLError):
            pass  # it went away, was too slow, or does not trust the certificate yet: nothing to tell anybody
        finally:
            sock.close()

    async def _first_byte(self, sock: socket.socket) -> bytes:
        loop = asyncio.get_running_loop()
        ready = loop.create_future()
        loop.add_reader(sock, lambda: ready.done() or ready.set_result(None))
        try:
            await ready
        finally:
            loop.remove_reader(sock)
        return sock.recv(1, socket.MSG_PEEK)

    async def _pass_on(self, sock: socket.socket) -> None:
        """Take the TLS off and carry the bytes both ways, unread, so there is no second reading of HTTP to disagree."""
        loop = asyncio.get_running_loop()
        reader = asyncio.StreamReader(loop=loop)
        protocol = asyncio.StreamReaderProtocol(reader, loop=loop)
        transport, _ = await loop.connect_accepted_socket(lambda: protocol, sock, ssl=self._settings,
                                                          ssl_handshake_timeout=HANDSHAKE_SECONDS,
                                                          ssl_shutdown_timeout=HEAD_SECONDS)
        writer, inner = asyncio.StreamWriter(transport, protocol, reader, loop), None
        try:
            inner_reader, inner = await asyncio.open_connection(HERE, int(self._inner.effective_port))
            used = [time.monotonic()]
            ways = {loop.create_task(self._carry(reader, inner, used)),
                    loop.create_task(self._carry(inner_reader, writer, used))}
            try:
                done: set = set()
                while not done and time.monotonic() - used[0] < IDLE_SECONDS:
                    done, _ = await asyncio.wait(ways, timeout=HANDSHAKE_SECONDS, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for way in ways:
                    way.cancel()
                await asyncio.gather(*ways, return_exceptions=True)
        finally:
            for end in (inner, writer):
                if end is not None:
                    end.close()
            try:
                async with asyncio.timeout(HEAD_SECONDS):
                    await writer.wait_closed()
            except (OSError, TimeoutError, ssl.SSLError):
                transport.abort()

    @staticmethod
    async def _carry(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, used: list[float]) -> None:
        while data := await reader.read(65536):
            used[0] = time.monotonic()
            writer.write(data)
            await writer.drain()
            used[0] = time.monotonic()

    async def _plain(self, sock: socket.socket) -> None:
        """Without TLS this port gives out two public things, neither of them a record: how to connect, and the home
        certificate. Everything else is sent to the same address with https."""
        loop, head = asyncio.get_running_loop(), b""
        async with asyncio.timeout(HEAD_SECONDS):
            while b"\r\n\r\n" not in head and len(head) < MOST_HEAD:
                more = await loop.sock_recv(sock, 2048)
                if not more:
                    return
                head += more
        await loop.sock_sendall(sock, self.plain_reply(head, sock.getsockname()[0]))
        sock.shutdown(socket.SHUT_WR)
        async with asyncio.timeout(1):  # let the reply arrive before the socket goes
            while await loop.sock_recv(sock, 2048):
                pass

    def plain_reply(self, head: bytes, address: str) -> bytes:
        """The whole reply to one plain request; asked over TLS or not, a page never sees it."""
        from dashboard.web import tls_pages
        line, host = FIRST_LINE.match(head), HOST_LINE.search(head)
        if line is None:
            return _reply("403 Forbidden", b"Use https for this address.\n", "text/plain; charset=utf-8")
        name = host.group(1).decode().lower() if host else ""
        name = name if name in self.names else address
        path = line.group(2).decode()
        found = tls_pages.without_tls(self.app, self.data_dir, path.split("?", 1)[0], f"https://{name}:{self.port}")
        if found is None:
            reply = _reply("307 Temporary Redirect", b"", "text/plain; charset=utf-8",
                           f"Location: https://{name}:{self.port}{path}")
        else:
            reply = _reply("200 OK", *found)
        return reply if line.group(1) == b"GET" else reply[:reply.index(b"\r\n\r\n") + 4]


def _reply(status: str, body: bytes, kind: str, *more: str) -> bytes:
    lines = [f"HTTP/1.1 {status}", f"Content-Type: {kind}", f"Content-Length: {len(body)}", "Connection: close",
             "Cache-Control: no-store", "X-Content-Type-Options: nosniff", "X-Frame-Options: DENY",
             "Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; "
             "form-action 'none'; frame-ancestors 'none'", *more]
    return "\r\n".join(lines).encode() + b"\r\n\r\n" + body
