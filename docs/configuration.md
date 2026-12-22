# Configuration
<!-- agent-hint
covers: each option of the command, which messages the bridge takes and what it posts
source: twitch_bridge/__main__.py, twitch_bridge/__init__.py, twitch_bridge/twitch.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/configuration.md | sort -u); do grep -qF -- "\"$f\"" twitch_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--python|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: troubleshooting.md
-->

This page lists the options of `hivemind-twitch-bridge` and tells you how a message moves through the bridge. `python -m twitch_bridge` runs the same command.

## Example

```bash
hivemind-twitch-bridge \
  --channel your_channel --nickname your_bot_login --oauth "oauth:<token>" \
  --tag @bot --tag @assistant \
  --access-key "<access key>" --password "<password>" \
  --host ws://192.168.1.100 --port 5678 --lang en-us
```

The help text of `--oauth` names `twitchapps.com/tmi`, and that token generator is discontinued ([issue 54](https://github.com/JarbasHiveMind/HiveMind-twitch-bridge/issues/54)). Get the token as [Twitch account](account.md) says.

## Options

| Option | Default | Effect |
| :--- | :--- | :--- |
| `--channel` | required | Channel to join, without `#` |
| `--oauth` | required | Chat token, `oauth:...` |
| `--tag` | `@bot` | Trigger tag. Repeat it for more tags |
| `--nickname` | `bot` | Login name of the bot account |
| `--lang` | `en-us` | Language of the utterances |
| `--access-key` | identity file | HiveMind access key |
| `--password` | identity file | HiveMind password |
| `--host` | `wss://127.0.0.1` | Server host, with `ws://` or `wss://` |
| `--port` | `5678` | Server port |
| `--self-signed` | off | Accept a self-signed certificate of the server |

The identity file is `~/.config/hivemind/twitch-bridge/_identity.json`. If it does not exist and the shared `~/.config/hivemind/_identity.json` exists, the bridge reads the shared file.

## Message flow

```mermaid
sequenceDiagram
    participant U as Chat user
    participant B as Bridge
    participant S as hivemind-core
    U->>B: message with a tag
    B->>S: recognizer_loop:utterance (context user)
    S->>B: speak (context user)
    B->>U: @user , reply
```

- The bridge changes the message to lower case.
- It takes the message only if it contains a tag, and removes each tag. The match ignores case.
- The utterance has the session id `twitch-<user name>`.
- On `hive.complete_intent_failure`, the bridge posts `I don't know how to answer that`.

## Python use

`connect_twitch_to_hivemind` connects to the server, starts the listener in a thread and returns the bridge. The connection fails after 10 handshake attempts.

```python
import time
from twitch_bridge.__main__ import connect_twitch_to_hivemind

connect_twitch_to_hivemind(
    channel="your_channel", oauth="oauth:<token>", nickname="your_bot_login",
    tags=["@bot"], access_key="<access key>", password="<password>",
    host="ws://192.168.1.100", port=5678,
)
while True:
    time.sleep(1)
```

## Test against Twitch

`tests/e2e/test_twitch_live.py` opens a real Twitch connection. It skips when `TWITCH_OAUTH`, `TWITCH_NICK` or `TWITCH_CHANNEL` is not set. It needs a checkout and the `test` extra.

| Variable | Meaning |
| :--- | :--- |
| `TWITCH_OAUTH` | Chat token |
| `TWITCH_NICK` | Login name of the bot |
| `TWITCH_CHANNEL` | Channel without `#` |
| `TWITCH_TRIGGER` | Optional trigger tag |

```bash
git clone https://github.com/JarbasHiveMind/HiveMind-twitch-bridge
cd HiveMind-twitch-bridge
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/python -m pytest tests/e2e/test_twitch_live.py
```

---
[← Server setup](setup.md) · [Home](index.md) · [Troubleshooting →](troubleshooting.md)
