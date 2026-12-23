# HiveMind Twitch Bridge
<!-- agent-hint
covers: what the bridge is, how to install it and one quickstart
source: twitch_bridge/__main__.py, pyproject.toml
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" readme.md | sort -u); do grep -qF -- "\"$f\"" twitch_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: docs/index.md
-->

This bridge connects the chat of a [Twitch](https://twitch.tv) channel to a [HiveMind](https://github.com/JarbasHiveMind/HiveMind-core) server (`hivemind-core`). A user writes a message with a trigger tag. The bridge sends the text to the server, and posts the spoken reply in the chat. The bridge is a HiveMind satellite.

```text
Twitch chat (IRC)  <->  hivemind-twitch-bridge  <->  hivemind-core
```

![The bridge logo](./twitch.png)

## Known defects

- A message that contains `:` arrives cut ([issue 50](https://github.com/JarbasHiveMind/HiveMind-twitch-bridge/issues/50)).

## Requirements

- Python 3.10 or later.
- A `hivemind-core` server that the bridge can reach, with an agent behind it.
- A Twitch account for the bot, with a chat token. See [Twitch account](docs/account.md).

## Install

```bash
uv pip install --prerelease=allow HiveMind-twitch-bridge
```

## Quickstart

The server must run, and it must have an agent. With the default settings, the agent is OpenVoiceOS on the server machine. With no agent, the chat gets no reply. [Server setup](docs/setup.md) gives the full path.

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

Replace `192.168.1.100` with the address of your server. In the chat of the channel, write `@bot what time is it?`.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Index](docs/index.md) | The reading order |
| [Twitch account](docs/account.md) | The bot account, its token and who can reach the server |
| [Server setup](docs/setup.md) | The full path from the server to the first reply |
| [Configuration](docs/configuration.md) | Options, identity file, message flow, container image |
| [Troubleshooting](docs/troubleshooting.md) | Errors and their repair |
| [HiveMind community docs: Twitch Bridge](https://jarbashivemind.github.io/HiveMind-community-docs/integrations/twitch/) | The bridge as a part of the HiveMind mesh |

## License

Apache 2.0. See [LICENSE](LICENSE).
