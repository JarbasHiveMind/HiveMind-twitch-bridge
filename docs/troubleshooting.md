# Troubleshooting
<!-- agent-hint
covers: the errors that the bridge and the server show, and their repair
source: twitch_bridge/__init__.py, twitch_bridge/twitch.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/troubleshooting.md | sort -u); do grep -qF -- "\"$f\"" twitch_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: configuration.md
-->

Each section starts with what you see.

## `HiveMind refused this identity: invalid api key`

The access key is wrong, or the server does not know it. Give the bridge the access key that `add-client` printed for it. `hivemind-core list-clients` on the server lists the registered clients.

## The bot stops answering

The Twitch connection is lost, and the listener does not recover ([issue 51](https://github.com/JarbasHiveMind/HiveMind-twitch-bridge/issues/51)). After a connection reset, the log shows `Socket error`. When Twitch closes the connection cleanly, the log shows nothing and the process uses CPU. Stop the bridge and start it again.

## A message arrives cut

A `:` in a chat message cuts it ([issue 50](https://github.com/JarbasHiveMind/HiveMind-twitch-bridge/issues/50)).

## The bot does not answer

- The message must contain a trigger tag.
- Check `--host`. It needs `ws://` for a server without TLS.
- The server must allow `recognizer_loop:utterance` for the client.
- Check the token and the channel name. See [Twitch account](account.md).

## `NodeIdentity not set`

The bridge has no access key or password. Give `--access-key` and `--password`, or store them with `hivemind-client --app twitch-bridge set-identity`.

## `Invalid Node ID!` from `allow-msg`

`allow-msg` and `reset-noise-pin` accept a node ID or an access key. They do not accept a client name. `hivemind-core list-clients` shows the node IDs.

## The server refuses the client key

The server records the key of a client on the first connection. A client with a new identity file has a new key. Remove the recorded key on the server, then start the bridge again. `hivemind-core list-clients` shows the node ID of the client:

```bash
hivemind-core reset-noise-pin "<node id>"
```

## The client refuses the server key

The client records the key of the server on the first connection. If you install the server again, remove the recorded key on the bridge machine:

```bash
hivemind-client --app twitch-bridge forget-server
```

---
[← Configuration](configuration.md) · [Home](index.md)
