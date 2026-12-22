# HiveMind Twitch Bridge documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o "([a-z0-9-]*\.md)" docs/index.md | tr -d "()" | sort -u)
see: ../readme.md
-->

With this bridge, the users of a Twitch chat talk to a HiveMind server.

The bridge takes a chat message that contains a trigger tag.

## Quickstart

```bash
uv pip install --prerelease=allow HiveMind-twitch-bridge
```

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

## Pages

| Page | What you get there |
| :--- | :--- |
| [Twitch account](account.md) | The bot account, its token and who can reach the server |
| [Server setup](setup.md) | The full path from the server to the first reply |
| [Configuration](configuration.md) | Options, identity file, message flow |
| [Troubleshooting](troubleshooting.md) | Errors and their repair |
