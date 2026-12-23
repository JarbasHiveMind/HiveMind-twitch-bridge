# Troubleshooting
<!-- agent-hint
covers: the errors that the bridge and the server show, and their repair
source: twitch_bridge/__init__.py, twitch_bridge/twitch.py, twitch_bridge/__main__.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/troubleshooting.md | sort -u); do grep -qF -- "\"$f\"" twitch_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: configuration.md
-->

Each section starts with what you see.

## `HiveMind refused this identity: invalid api key`

The access key is wrong, or the server does not know it. Give the bridge the access key that `add-client` printed for it. `hivemind-core list-clients` on the server lists the registered clients.

## `the password is wrong`

The full error is `the password is wrong: the server rejected the Noise PSK derived from it`. Give the bridge the password that `add-client` printed for this access key.

## `timed out waiting for handshake`

The bridge did not complete the handshake with the server after 10 retries, and the command stops.

- Make sure that `hivemind-core listen` runs on the server.
- Check `--host` and `--port`. A server without TLS needs `ws://`.

## `Twitch: Login authentication failed`

Twitch refused the token. The command continues to run. When Twitch closes the connection, the bridge tries again with the same token. Stop the command, then start it with a valid token. See [Twitch account](account.md).

The line `Connected to irc.chat.twitch.tv` means that the bridge sent the login. It does not mean that Twitch accepted it.

## The bot does not answer

- The message must contain a trigger tag.
- The server must allow `recognizer_loop:utterance` for the client. `hivemind-core allow-msg recognizer_loop:utterance "<node id>"` gives this permission.
- The server must have an agent. With the default settings, OpenVoiceOS must run on the server machine.
- A skill must speak a reply. See [Message flow](configuration.md#message-flow).
- Read the log for a `Twitch:` error. Check the token and the channel name.

## The Twitch connection is lost

The log shows the error, for example `Connection closed by the server`, then `Connecting again in 1 seconds`. The bridge connects again without a restart. A reply that arrives while Twitch is unreachable can be lost.

The bridge sets no time limit on a quiet connection. When the network drops without a close, the bridge can wait for a long time. Stop it and start it again.

## A message arrives cut

The bridge keeps only the text before the first `:`, and it also drops the character before the `:`. For example, `at 10:30 tell me` arrives as `at 1` ([issue 50](https://github.com/JarbasHiveMind/HiveMind-twitch-bridge/issues/50)).

## `NodeIdentity not set`

The bridge has no access key or password. Give `--access-key` and `--password`, or store them with `hivemind-client --app twitch-bridge set-identity`.

## `Invalid Node ID!` from `allow-msg`

`allow-msg` and `reset-noise-pin` accept a node ID or an access key. They do not accept a client name. `hivemind-core list-clients` shows the node IDs.

## `client Noise static key contradicts the pinned key`

The server records the key of a client on the first connection. A client with another identity file has another key. Remove the recorded key on the server, then start the bridge again. `hivemind-core list-clients` shows the node ID of the client:

```bash
hivemind-core reset-noise-pin "<node id>"
```

## `server Noise static key CHANGED`

The key of the server differs from the key that the bridge recorded on the first connection. If you did not install the server again, another machine can be answering at that address. If you did, remove the recorded key on the bridge machine. Give the host and the port of the server:

```bash
hivemind-client --app twitch-bridge forget-server --host ws://192.168.1.100 --port 5678
```

---
[← Configuration](configuration.md) · [Home](index.md)
