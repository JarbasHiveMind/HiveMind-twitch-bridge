# AGENTS.md

`HiveMind-twitch-bridge` is a HiveMind satellite whose input and output are the chat of a Twitch channel. It sends a tagged message to `hivemind-core` as `recognizer_loop:utterance` and posts each `speak` in the chat.

## Map

| Path | Content |
| :--- | :--- |
| `twitch_bridge/__init__.py` | `JarbasTwitchBridge`: connection, tags and message flow |
| `twitch_bridge/__main__.py` | `hivemind-twitch-bridge` command |
| `twitch_bridge/twitch.py` | `Twitch`: IRC client over TLS that connects again after a loss |
| `tests/` | Unit tests. `tests/e2e/` has a real `hivemind-core` test and a live Twitch test |
| `examples/echobot.py`, `Dockerfile` | Echo script and container image |
| `docs/index.md` | Reading order of the user docs |

## Setup and test

```bash
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e ".[test,e2e]"
.venv/bin/python -m pytest tests/ -q
```

## Rules

- `__init__` connects the client that it builds, one time. A caller that gives `bus` owns that connection.
- `connect()` passes `handshake_max_retries`. Without a limit, a bad server blocks the call with no end.
- The IRC listener runs in a plain thread. There is no asyncio loop.
- `Twitch` checks the certificate and the host name before it sends the token. `tests/test_irc_connection.py` holds this rule.
- The identity uses the application name `twitch-bridge`.
- The server controls which message types the client can send. The bridge sends only `recognizer_loop:utterance`.
- Post the server answer with only the `@user , ` prefix.

## Pull requests

- Open a draft pull request against `dev`. Do not push to `dev` or `master`.
- Use conventional commits. Use `feat:` only for a change that a user can see.
- Keep floor pins only, with no lockfile. Do not add a GPL or AGPL dependency.
- Put an AI disclosure at the top of each pull request and issue that an agent writes.
- Do not edit `CHANGELOG.md` or `version.py`.
