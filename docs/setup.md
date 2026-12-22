# Server setup
<!-- agent-hint
covers: the steps from a new server to the first reply in the chat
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

```text
Database backend: SQLiteDB
Credentials added to database!

Node ID: 4
Admin Privileges: False
Friendly Name: twitch-bridge
Access Key: ebb82633f97f175864e13d36ed354bdf
Password: 26f63318a9b601fe2b434991e0f6e240
Allowed Message Types: recognizer_loop:utterance
```

On the bridge machine, start the bridge:

```bash
hivemind-twitch-bridge \
  --channel your_channel --nickname your_bot_login \
  --oauth "oauth:<token>" --tag @bot \
  --access-key "<access key>" --password "<password>" \
  --host ws://192.168.1.100
```

## Steps

1. Install [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) on the server, then start it. Its documentation tells you how to select the agent that answers.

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

   Give `--host` on each start. The default is `wss://127.0.0.1`, and `hivemind-core` does not use TLS with its default settings. The bridge reads no host and no port from the identity file.

6. In the chat of the channel, write `@bot what time is it?`.

To keep the key and the password off the command line, store them one time. Then start the bridge without `--access-key` and `--password`:

```bash
hivemind-client --app twitch-bridge set-identity \
  --key "<access key>" --password "<password>" --host ws://192.168.1.100
```

---
[← Twitch account](account.md) · [Home](index.md) · [Configuration →](configuration.md)
