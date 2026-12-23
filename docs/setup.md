# Server setup
<!-- agent-hint
covers: the steps from a server with no clients to the first reply in the chat
source: twitch_bridge/__main__.py, twitch_bridge/__init__.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/setup.md | sort -u); do grep -qF -- "\"$f\"" twitch_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: configuration.md
-->

This page takes you from a server with no clients to a reply in a Twitch chat.

## Example

On the server, add a client for the bridge. The command makes the access key and the password:

```bash
hivemind-core add-client --name twitch-bridge --allow recognizer_loop:utterance
```

The command prints the node ID, the access key and the password of the client.

On the bridge machine, start the bridge:

```bash
hivemind-twitch-bridge \
  --channel your_channel --nickname your_bot_login \
  --oauth "oauth:<token>" --tag @bot \
  --access-key "<access key>" --password "<password>" \
  --host ws://192.168.1.100
```

## Steps

1. Install [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) on the server, then start it. It needs Python 3.11 or later.

   The agent behind the server answers the questions. With the default settings, the agent is [OpenVoiceOS](https://github.com/OpenVoiceOS), and `hivemind-core` connects to its message bus at `127.0.0.1:8181`. Start OpenVoiceOS first. With no agent, the chat gets no reply.

   ```bash
   uv pip install --prerelease=allow hivemind-core
   hivemind-core listen
   ```

2. Add the client with `add-client`, as in the example. A client can send only the message types that the server allows. The bridge sends one type, `recognizer_loop:utterance`.

   For a client that exists, give its node ID or its access key. `add-client` prints the node ID, and `hivemind-core list-clients` shows it. The server does not accept the client name here:

   ```bash
   hivemind-core allow-msg recognizer_loop:utterance "<node id>"
   ```

   If you give your own `--password` to `add-client`, make it long. The server refuses a password that is easy to guess.

3. Get the bot account and the token. See [Twitch account](account.md).

4. Install the bridge.

   ```bash
   uv pip install --prerelease=allow HiveMind-twitch-bridge
   ```

5. Start the bridge.

   ```bash
   hivemind-twitch-bridge \
     --channel your_channel --nickname your_bot_login \
     --oauth "oauth:<token>" --tag @bot \
     --access-key "<access key>" --password "<password>" \
     --host ws://192.168.1.100
   ```

   Give `--host` on each start. The default is `wss://127.0.0.1`, and `hivemind-core` does not use TLS with its default settings, so use `ws://`. The bridge reads no host and no port from the identity file.

6. In the chat of the channel, write `@bot what time is it?`.

To start the bridge without the key and the password on its command line, store them one time:

```bash
hivemind-client --app twitch-bridge set-identity \
  --key "<access key>" --password "<password>" --host ws://192.168.1.100
```

Then start the bridge without `--access-key` and `--password`. Give `--host` as before.

---
[← Twitch account](account.md) · [Home](index.md) · [Configuration →](configuration.md)
