# Clients

[Setup](setup.md) · [Configuration](configuration.md) · [Media tools](tools.md) · [Clients](clients.md) · [API](api.md) · [The app](app.md) · [Operations](operations.md)

How a program on this Mac or another device uses the models and the tools.

## The two endpoints

Pinecone gives clients two addresses, both shown in the menu bar app with a button to copy each:

| Endpoint | What it is | Default |
|---|---|---|
| Models | An OpenAI-compatible API. The `model` in a request names an entry of the config; Pinecone loads it if needed. | `http://127.0.0.1:8080/v1`; this Mac's network name once `listen` is `0.0.0.0` |
| Media tools | An MCP server (streamable HTTP) with one tool for each entry under `"tools"`. | `http://127.0.0.1:8090/mcp` |

Both want `Authorization: Bearer <access token>`.

## Keys and tokens

Every request needs `Authorization: Bearer <key>`.

- **Access tokens** are for clients: other devices, apps, coding agents. Make and revoke them in the app's
  Settings, or with `POST /scheduler/mint {"name": "..."}` and `POST /scheduler/revoke {"id": "..."}`.
  A token can use the models, the leases and the media server. It cannot change settings or tokens.
  Only hashes of the tokens are stored (`tokens.json`), so a token is shown once, when it is made.
  A revoked token can go on working on the media server for up to a minute.
- **The scheduler's own key** (`internal-key.txt`) can do everything. It is for the app and for
  tools on the same Mac. `/health` tells callers on the same Mac where that file is, which is how the app
  finds it without being told.

The model servers themselves listen on `127.0.0.1` only and have no key; clients reach them through the scheduler.

## Connecting a client

Anything that speaks the OpenAI API works: give it the Models address shown under Endpoints in the app as
the base URL, an access token as the API key, and a model name from your config.

    curl http://YOUR-MAC:8080/v1/chat/completions -H "Authorization: Bearer $PINECONE_TOKEN" \
      -H "Content-Type: application/json" -d '{"model": "small", "messages": [{"role": "user", "content": "Hello"}]}'

## pine

The app's **For pine** button, under Endpoints, copies instructions for a [pine](https://github.com/pmndre/pine)
agent: a provider for pine's `models.json` with every chat model (context, pictures and thinking levels, from
what each model's entry says; see [Configuration](configuration.md#what-clients-are-told)), the media server as
an MCP server for `pine.json`, and what to do with the decision and embedding models. Paste it into a
conversation with pine's main agent. The token is not in it: make one in Settings and put it into pine's
`.env` as `PINECONE_TOKEN`. `Pinecone --pine` prints the same text.

pine takes an MCP server over plain http only on its own computer. A pine on another computer needs an https
address in front of the media server.

`examples/pine-models.json` shows the shape of one model's entry.

## Talking to a voice service

A full-duplex voice model listens and speaks at the same time, so it is a conversation, not a request. It runs as a
service in the config, and a client reaches it with a WebSocket through the scheduler:
`ws://YOUR-MAC:8080/scheduler/connect/<service>`, with the same `Authorization` header. The scheduler loads the
service, holds it while the socket is open, and passes everything through; what goes over the socket is the
service's own business.

`examples/talk.py` does this with the computer's microphone and speakers, for a service that sends and takes raw
PCM16 mono audio at 24 kHz, as Sophon-Realtime's `serve.py` does. It needs only `uv`:

    PINECONE_TOKEN=pc-... uv run examples/talk.py --url http://YOUR-MAC:8080 --service sophon

On the Mac that runs Pinecone, the URL and the token can be left out. Use headphones if you can.

## Files, from a client's point of view

A client on another computer shares no disk with the server. A tool that makes a file answers with a link; a tool that takes a file wants it sent first. [Media tools](tools.md#files) has the details. In short:

- **A result:** download the `url` from the answer. It needs no key and works for a week (less if `keep_days` is shorter). Do not put the link itself into a chat reply as a picture or sound; save the file, then use the saved copy.
- **A file of your own:** call `upload_link` and send the file to the link it gives (`curl -T`), or pass its bytes to `put_file`; then give the tool the name you got back.
