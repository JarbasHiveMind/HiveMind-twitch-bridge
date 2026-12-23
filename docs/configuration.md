# Configuration
<!-- agent-hint
covers: each option of the command, which messages the bridge takes, what it posts and the container image
source: twitch_bridge/__main__.py, twitch_bridge/__init__.py, twitch_bridge/twitch.py, Dockerfile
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
| `--tag` | `@bot` | Trigger tag. Repeat it for more tags. A tag that you give replaces `@bot` |
| `--nickname` | `bot` | Login name of the bot account |
| `--lang` | `en-us` | Language of the utterances |
| `--access-key` | identity file | HiveMind access key |
| `--password` | identity file | HiveMind password |
| `--host` | `wss://127.0.0.1` | Server host, with `ws://` or `wss://` |
| `--port` | `5678` | Server port |
| `--self-signed` | off | Do not check the TLS certificate of the server |

The identity file is `~/.config/hivemind/twitch-bridge/_identity.json`. If it does not exist and the shared `~/.config/hivemind/_identity.json` exists, the bridge reads the shared file. The bridge keeps its own node key and the recorded key of the server with the identity file.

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
- A tag matches at each position, also inside a longer word. `@bot` matches `@botanist`.
- The utterance has the session id `twitch-<user name>`.
- The bridge posts each `speak` whose context holds the Twitch user name.
- The bridge posts `I don't know how to answer that` only on a message of type `hive.complete_intent_failure`. `hivemind-core` and its OpenVoiceOS agent do not send that type. When no intent and no skill answers a question, the chat gets no reply.

## Twitch connection

The bridge connects to `irc.chat.twitch.tv` on port 6697 with TLS. The command has no option for another host or port. When the connection is lost, the bridge connects again. It waits 1 second, and the wait doubles after each failure, to a limit of 60 seconds. The wait goes back to 1 second when Twitch accepts the login and the channel.

## Python use

`connect_twitch_to_hivemind` connects to the server, starts the listener in a thread and returns the bridge. It raises an error when the handshake with the server is not complete after 10 retries. `stop()` on the bridge stops the Twitch listener.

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

## Container image

The repository has a `Dockerfile`. Build the image from a checkout and give the settings as environment variables:

```bash
git clone https://github.com/JarbasHiveMind/HiveMind-twitch-bridge
cd HiveMind-twitch-bridge
docker build -t hivemind-twitch-bridge .
docker run -d \
  -e TWITCH_CHANNEL=your_channel -e TWITCH_NICKNAME=your_bot_login \
  -e TWITCH_OAUTH="oauth:<token>" \
  -e HIVEMIND_ACCESS_KEY="<access key>" -e HIVEMIND_PASSWORD="<password>" \
  -e HIVEMIND_HOST=ws://192.168.1.100 \
  -v twitch-bridge-identity:/root/.config/hivemind \
  hivemind-twitch-bridge
```

| Variable | Image default | Option of the command |
| :--- | :--- | :--- |
| `TWITCH_CHANNEL` | none, required | `--channel` |
| `TWITCH_OAUTH` | none, required | `--oauth` |
| `TWITCH_NICKNAME` | `hivemind_bot` | `--nickname` |
| `HIVEMIND_ACCESS_KEY` | none | `--access-key` |
| `HIVEMIND_PASSWORD` | none | `--password` |
| `HIVEMIND_HOST` | a placeholder name, always set it | `--host` |
| `HIVEMIND_PORT` | `5678` | `--port` |
| `HIVEMIND_LANG` | `en-us` | `--lang` |

The volume keeps the node key of the bridge. Without it, a container that you create again has another key, and the server refuses it. See [Troubleshooting](troubleshooting.md).

The image passes no `--tag` and no `--self-signed`, so the trigger tag is `@bot`. It ignores arguments after the image name.

## Test against Twitch

`tests/e2e/test_twitch_live.py` opens a real Twitch connection. It skips when `TWITCH_OAUTH`, `TWITCH_NICK` or `TWITCH_CHANNEL` is not set. It posts a message in the channel. It passes only when it receives a chat line in 30 seconds. It needs a checkout and the `test` extra.

| Variable | Meaning |
| :--- | :--- |
| `TWITCH_OAUTH` | Chat token |
| `TWITCH_NICK` | Login name of the bot |
| `TWITCH_CHANNEL` | Channel without `#` |
| `TWITCH_TRIGGER` | Optional tag at the start of the posted message |

```bash
git clone https://github.com/JarbasHiveMind/HiveMind-twitch-bridge
cd HiveMind-twitch-bridge
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/python -m pytest tests/e2e/test_twitch_live.py
```

---
[← Server setup](setup.md) · [Home](index.md) · [Troubleshooting →](troubleshooting.md)
