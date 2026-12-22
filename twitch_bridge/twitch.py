import socket
import ssl
import threading
import time

from ovos_utils.log import LOG

CONNECT_TIMEOUT = 30
# seconds to wait before a new connection: doubled after each failure
MIN_RECONNECT_WAIT = 1
MAX_RECONNECT_WAIT = 60


class Twitch:
    def __init__(self, channel, oauth, nickname="bot", port=6697,
                 host="irc.chat.twitch.tv"):
        self.nickname = nickname
        self.channel = channel
        self.oauth = oauth
        self.port = port
        self.host = host
        self._connected = False
        self._running = False
        self._stopped = False
        self._socket = None
        self._connect_lock = threading.Lock()

    def connect(self):
        # Connecting to Twitch IRC by passing credentials and
        # joining a certain channel
        with self._connect_lock:
            if self._connected:
                return
            self._fail_if_stopped()
            raw = socket.create_connection((self.host, self.port),
                                           timeout=CONNECT_TIMEOUT)
            # checks the certificate and the host name before the token is sent
            self._socket = ssl.create_default_context().wrap_socket(
                raw, server_hostname=self.host)
            try:
                self._fail_if_stopped()
                self._socket.settimeout(None)
                self._socket.send(
                    b"PASS " + bytes(self.oauth, encoding="utf-8") + b"\r\n")
                self._socket.send(
                    b"NICK " + bytes(self.nickname, encoding="utf-8") + b"\r\n")
                self._socket.send(
                    b"JOIN #" + bytes(self.channel, encoding="utf-8") + b" \r\n")
                self._connected = True
                # after _connected, so that a stop at any moment is seen here
                # or finds the socket and closes it
                self._fail_if_stopped()
            except Exception:
                self._disconnect()
                raise
        self.on_connect()

    def _fail_if_stopped(self):
        if self._stopped:
            raise ConnectionError("The Twitch client is stopped")

    def send_message(self, message):
        if not self._connected:
            self.connect()
        msg = bytes("PRIVMSG #" + self.channel + " :" + message + "\r\n",
                    encoding="utf-8")
        self._socket.send(msg)

    def listen(self):
        readbuffer = b""
        MODT = False
        wait = MIN_RECONNECT_WAIT
        self._stopped = False
        self._running = True
        while self._running:
            try:
                if not self._connected:
                    self.connect()
                data = self._socket.recv(1024)
                if not data:
                    raise ConnectionError("Connection closed by the server")
                readbuffer = readbuffer + data
                temp = readbuffer.split(b"\n")
                readbuffer = temp.pop()

                for line in temp:
                    line = line.decode("utf-8", errors="replace")
                    # Splits the given string so we can work with it better
                    parts = line.split(":")
                    # Checks whether the message is PING because
                    # its a method of Twitch to check if you're afk
                    if parts[0].strip() == "PING":
                        msg = bytes("PONG %s\r\n" % parts[1], encoding="utf-8")
                        self._socket.send(msg)
                    else:
                        # Only works after twitch is done announcing stuff
                        # (MODT = Message of the day)
                        if not MODT:
                            if line.startswith(":tmi.twitch.tv NOTICE"):
                                # a refused login, for example
                                LOG.error("Twitch: " + parts[-1].strip())
                            for l in parts:
                                if "End of /NAMES list" in l:
                                    MODT = True
                                    wait = MIN_RECONNECT_WAIT
                            continue
                        if "QUIT" not in parts[1] and \
                                "JOIN" not in parts[1] and \
                                "PART" not in parts[1]:
                            try:
                                message = parts[2][:len(parts[2]) - 1]
                            except:
                                continue
                            # Sets the username variable to the actual username
                            username = parts[1].split("!")[0]
                            self.on_message(username, message)
            except Exception as e:
                if not self._running:
                    break
                self.on_error(str(e))
                self._disconnect()
                readbuffer = b""
                MODT = False
                LOG.info(f"Connecting again in {wait} seconds")
                time.sleep(wait)
                wait = min(wait * 2, MAX_RECONNECT_WAIT)

    def _disconnect(self):
        self._connected = False
        if self._socket:
            try:
                # Wakes a listener that waits in recv. SSLSocket.shutdown drops
                # the TLS layer first, and then a send in another thread could
                # go out in clear text.
                socket.socket.shutdown(self._socket, socket.SHUT_RDWR)
            except OSError:
                pass  # not connected any more
            self._socket.close()

    def stop_listening(self):
        self._stopped = True
        self._running = False
        self._disconnect()

    def on_connect(self):
        LOG.info("Connected to " + self.host)

    def on_message(self, username, message):
        LOG.info("Received Twitch message from: " + username)
        LOG.info("Message: " + message)

    def on_error(self, error):
        LOG.error(error)
