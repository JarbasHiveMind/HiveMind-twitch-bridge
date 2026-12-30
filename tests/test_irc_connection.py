"""``Twitch`` against a local IRC stand-in with TLS. No real Twitch is used."""
import datetime
import queue
import socket
import ssl
import struct
import threading
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from ovos_bus_client import Message

from twitch_bridge import JarbasTwitchBridge
from twitch_bridge import twitch as twitch_module
from twitch_bridge.twitch import Twitch

TOKEN = "oauth:not-a-real-token"


@pytest.fixture
def certificate(tmp_path):
    """A self-signed certificate for ``localhost``."""
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "stand-in")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder()
            .subject_name(name).issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), False)
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), True)
            .sign(key, hashes.SHA256()))
    path = tmp_path / "stand-in.pem"
    path.write_bytes(
        cert.public_bytes(serialization.Encoding.PEM) +
        key.private_bytes(serialization.Encoding.PEM,
                          serialization.PrivateFormat.PKCS8,
                          serialization.NoEncryption()))
    return path


class IRCStandIn:
    def __init__(self, certificate):
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(certificate)
        self.lines = queue.Queue()
        self.handshake_errors = queue.Queue()
        self._reset_client = None
        self.accepted = queue.Queue()
        self.handshake_allowed = threading.Event()
        self.handshake_allowed.set()
        self._listener = socket.create_server(("127.0.0.1", 0))
        self.port = self._listener.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            try:
                raw, _ = self._listener.accept()
            except OSError:
                return
            self.accepted.put(raw)
            self.handshake_allowed.wait(20)
            try:
                self.client = self.context.wrap_socket(raw, server_side=True)
            except OSError as e:
                self.handshake_errors.put(e)
                continue
            threading.Thread(target=self._read, args=(self.client,), daemon=True).start()

    def _read(self, client):
        client.settimeout(0.1)
        buffer = b""
        with client:
            while client is not self._reset_client:
                try:
                    data = client.recv(4096)
                except TimeoutError:
                    continue
                except OSError:
                    return
                if not data:
                    return
                *lines, buffer = (buffer + data).split(b"\r\n")
                for line in lines:
                    self.lines.put(line.decode().strip())

    def expect_login(self):
        assert [self.lines.get(timeout=20) for _ in range(3)] == [
            f"PASS {TOKEN}", "NICK bot", "JOIN #channel"]
        self.send(":tmi.twitch.tv 366 bot #channel :End of /NAMES list")

    def send(self, line):
        self.client.sendall(line.encode() + b"\r\n")

    def chat(self, text):
        self.send(f":alice!alice@alice.tmi.twitch.tv PRIVMSG #channel :{text}")

    def hang_up(self):
        self.client.shutdown(socket.SHUT_RDWR)

    def reset(self):
        # with no linger, the close in _read sends a TCP reset
        self.client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER,
                               struct.pack("ii", 1, 0))
        self._reset_client = self.client

    def close(self):
        self._listener.close()


@pytest.fixture
def server(certificate):
    server = IRCStandIn(certificate)
    yield server
    server.close()


def test_the_default_server_is_the_tls_port_that_twitch_documents():
    # https://dev.twitch.tv/docs/chat/irc/ : irc://irc.chat.twitch.tv:6697
    twitch = Twitch("channel", TOKEN)
    assert (twitch.host, twitch.port) == ("irc.chat.twitch.tv", 6697)


def test_the_token_is_not_readable_on_the_network():
    received = queue.Queue()
    listener = socket.create_server(("127.0.0.1", 0))

    def read_first_bytes():
        client, _ = listener.accept()
        received.put(client.recv(4096))
        client.close()

    threading.Thread(target=read_first_bytes, daemon=True).start()
    try:
        Twitch("channel", TOKEN, host="localhost",
               port=listener.getsockname()[1]).connect()
    except OSError:
        pass  # the listener does not speak TLS
    data = received.get(timeout=20)
    listener.close()
    assert TOKEN.encode() not in data
    assert data[:1] == b"\x16"  # a TLS handshake record


@pytest.mark.parametrize("trusted, host, reason", [
    (False, "localhost", "self-signed certificate"),
    (True, "127.0.0.1", "IP address mismatch"),
])
def test_no_token_for_a_server_that_fails_the_checks(
        server, certificate, monkeypatch, trusted, host, reason):
    if trusted:
        monkeypatch.setenv("SSL_CERT_FILE", str(certificate))
    twitch = Twitch("channel", TOKEN, host=host, port=server.port)
    with pytest.raises(ssl.SSLCertVerificationError, match=reason):
        twitch.connect()
    server.handshake_errors.get(timeout=20)
    assert server.lines.empty()


@pytest.fixture
def waits(monkeypatch):
    """The seconds that the listener waits, without the real wait."""
    waits = []
    monkeypatch.setattr(twitch_module, "time", SimpleNamespace(sleep=waits.append),
                        raising=False)
    return waits


@pytest.fixture
def twitch(server, certificate, monkeypatch, waits):
    """A client that trusts the stand-in and keeps its messages and errors."""
    monkeypatch.setenv("SSL_CERT_FILE", str(certificate))
    twitch = Twitch("channel", TOKEN, host="localhost", port=server.port)
    twitch.messages = queue.Queue()
    twitch.on_message = lambda *args: twitch.messages.put(args)
    twitch.errors = []
    twitch.on_error = twitch.errors.append
    yield twitch
    twitch.stop_listening()


def _listen(twitch):
    thread = threading.Thread(target=twitch.listen, daemon=True)
    thread.start()
    return thread


@pytest.mark.parametrize("lose", [IRCStandIn.hang_up, IRCStandIn.reset])
def test_a_lost_connection_is_made_again(server, twitch, waits, lose):
    _listen(twitch)
    for text in ("before", "after", "after again"):
        server.expect_login()
        server.chat(text)
        assert twitch.messages.get(timeout=20) == ("alice", text)
        # the listener thread waits in recv() during this send
        twitch.send_message("answer to " + text)
        assert server.lines.get(timeout=20) == f"PRIVMSG #channel :answer to {text}"
        lose(server)
    server.expect_login()
    # each connection joined the channel, so the wait starts at one second again
    assert waits == [1, 1, 1]


def test_a_partial_line_does_not_go_into_the_next_connection(server, twitch):
    _listen(twitch)
    server.expect_login()
    server.client.sendall(b":alice!alice@alice.tmi.twitch.tv PRIVMSG #channel :hal")
    server.hang_up()
    assert [server.lines.get(timeout=20) for _ in range(3)][0] == f"PASS {TOKEN}"
    server.send("PING :tmi.twitch.tv")
    assert server.lines.get(timeout=20) == "PONG tmi.twitch.tv"


def test_colons_in_chat_are_preserved(server, twitch):
    _listen(twitch)
    server.expect_login()
    for text in ("@bot what time is it: now", ":meet at 10:30: "):
        server.chat(text)
        assert twitch.messages.get(timeout=20) == ("alice", text)


def test_a_long_line_with_multibyte_characters_is_complete(server, twitch, waits):
    # 1600 bytes: more than one read, and the first read ends inside a character
    text = "\N{GRINNING FACE}" * 400
    _listen(twitch)
    server.expect_login()
    server.chat(text)
    assert twitch.messages.get(timeout=20) == ("alice", text)
    assert (twitch.errors, waits) == ([], [])


def test_a_refused_token_gives_a_log_line(server, twitch, monkeypatch):
    logged = queue.Queue()
    monkeypatch.setattr(twitch_module.LOG, "error", logged.put)
    _listen(twitch)
    assert server.lines.get(timeout=20) == f"PASS {TOKEN}"
    server.send(":tmi.twitch.tv NOTICE * :Login authentication failed")
    assert logged.get(timeout=20) == "Twitch: Login authentication failed"


def test_a_quiet_channel_is_not_a_lost_connection(server, twitch, monkeypatch, waits):
    monkeypatch.setattr(twitch_module, "CONNECT_TIMEOUT", 0.5)
    _listen(twitch)
    server.expect_login()
    with pytest.raises(queue.Empty):
        server.lines.get(timeout=1.5)
    server.chat("hello")
    assert twitch.messages.get(timeout=20) == ("alice", "hello")
    assert (twitch.errors, waits) == ([], [])


def test_two_threads_make_one_connection(server, twitch):
    server.handshake_allowed.clear()
    threads = [threading.Thread(target=twitch.connect) for _ in range(2)]
    for thread in threads:
        thread.start()
    server.accepted.get(timeout=20)
    server.handshake_allowed.set()
    for thread in threads:
        thread.join(20)
        assert not thread.is_alive()
    server.expect_login()
    assert server.accepted.empty()


def test_a_stop_ends_a_listener_that_waits_for_data(server, twitch, waits):
    thread = _listen(twitch)
    server.expect_login()
    server.chat("hello")
    twitch.messages.get(timeout=20)
    twitch.stop_listening()
    thread.join(20)
    assert not thread.is_alive()
    assert (twitch.errors, waits) == ([], [])
    assert server.accepted.qsize() == 1


def test_a_stop_during_the_handshake_sends_no_token(server, twitch):
    server.handshake_allowed.clear()
    thread = _listen(twitch)
    server.accepted.get(timeout=20)
    twitch.stop_listening()
    server.handshake_allowed.set()
    thread.join(20)
    assert not thread.is_alive()
    assert twitch._connected is False
    assert twitch._socket.fileno() == -1
    assert server.lines.empty()


def test_a_stop_during_the_login_closes_the_connection(server, twitch, monkeypatch):
    real_send = ssl.SSLSocket.send

    def send(sock, data, *args):
        sent = real_send(sock, data, *args)
        if data.startswith(b"JOIN"):
            twitch._stopped = True
        return sent

    monkeypatch.setattr(ssl.SSLSocket, "send", send)
    with pytest.raises(ConnectionError, match="stopped"):
        twitch.connect()
    assert twitch._connected is False
    assert twitch._socket.fileno() == -1


def test_a_late_answer_does_not_log_in_after_a_stop(server, twitch):
    bridge = JarbasTwitchBridge("channel", TOKEN, bus=MagicMock())
    bridge.twitch = twitch
    bridge.start()
    server.expect_login()
    bridge.stop()
    with pytest.raises(ConnectionError, match="stopped"):
        bridge.handle_speak(Message("speak", {"utterance": "late reply"},
                                    {"user": {"twitch_username": "alice"}}))
    assert server.accepted.qsize() == 1
    assert server.lines.empty()


def test_a_stopped_client_can_listen_again(server, twitch):
    thread = _listen(twitch)
    server.expect_login()
    twitch.stop_listening()
    thread.join(20)
    _listen(twitch)
    server.expect_login()
    server.chat("hello")
    assert twitch.messages.get(timeout=20) == ("alice", "hello")


def test_the_wait_between_attempts_grows_to_one_minute(monkeypatch):
    unused = socket.create_server(("127.0.0.1", 0))
    port = unused.getsockname()[1]
    unused.close()
    twitch = Twitch("channel", TOKEN, host="localhost", port=port)
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        if len(waits) == 8:
            twitch.stop_listening()

    monkeypatch.setattr(twitch_module, "time", SimpleNamespace(sleep=sleep), raising=False)
    twitch.listen()
    assert waits == [1, 2, 4, 8, 16, 32, 60, 60]
