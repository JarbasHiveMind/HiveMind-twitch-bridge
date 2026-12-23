# Twitch account
<!-- agent-hint
covers: how to get the bot account and its chat token, and who can reach the server
source: twitch_bridge/twitch.py
generated: no
verify: for f in $(grep -ohE -- "--[a-z][a-z-]*" docs/account.md | sort -u); do grep -qF -- "\"$f\"" twitch_bridge/__main__.py || case $f in --app|--shared|--name|--allow|--allow-weak-password|--access-key|--prerelease|--python|--key|--password|--host|--port|--publish) ;; *) exit 1;; esac; done
see: setup.md
-->

The bridge logs in to Twitch chat with a token. This page tells you what you must have.

## The account and the token

1. Make a Twitch account for the bot.
2. [Register an application](https://dev.twitch.tv/docs/authentication/register-app/) in the Twitch developer console.
3. Run an [OAuth flow](https://dev.twitch.tv/docs/authentication/getting-tokens-oauth/) as the bot account, with the scopes `chat:read` and `chat:edit`. The result is a user access token. See [Twitch chat authentication](https://dev.twitch.tv/docs/irc/authenticate-bot/).
4. Give the token to `--oauth` with the prefix `oauth:`. Give the login name of the account to `--nickname`.
5. Give the channel name without `#` to `--channel`. The channel of the bot account works.

If the token becomes public, revoke it and get another one.

The bridge connects to `irc.chat.twitch.tv` on port 6697 with TLS. It checks the certificate and the host name before it sends the token. Use an account that you made only for the bot.

## Test the token without a HiveMind server

`examples/echobot.py` posts `I am EchoBot` when it connects. Then it sends each chat message back to the channel. The installed package does not contain the file, so get a checkout:

```bash
git clone https://github.com/JarbasHiveMind/HiveMind-twitch-bridge
cd HiveMind-twitch-bridge
uv venv && uv pip install --python .venv/bin/python --prerelease=allow -e .
```

Set `PASS` and `CHANNELNAME` in `examples/echobot.py`. The file gives no login name, so the script logs in as `bot`. Add `nickname="your_bot_login"` to the `EchoBot(...)` call. Then run the script:

```bash
.venv/bin/python examples/echobot.py
```

## Who can reach the server

Each person in the chat who writes a trigger tag can send utterances to your server. The command has no option to limit the persons. All of them use the permissions of the one client of the bridge.

---
[Home](index.md) · [Server setup →](setup.md)
