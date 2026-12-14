# Health receiver

A tiny web server that receives health data (sleep, steps) pushed from my phone and saves it at home.

## The chain

```
watch --> watch's phone app --> Android Health Connect --> Life Dashboard Companion (phone app, free)
      --> this receiver on the home server, over a private network --> one raw JSON file per delivery
```

- The receiver saves each delivery **unread**, exactly as it arrived, in a folder per day. Reading and charting the data is a later step; keeping the raw copy first means nothing is lost if the parser changes.
- The log records each delivery's time, file name, size, content type and encoding, the header names (not their values) when a new set first appears, and the sender's address when a request is rejected. Never the health data or the token.
- Python standard library only, one file, in its own container.

## Security - read before using

- **Plain HTTP with a long secret token in the URL path.** That is only acceptable on a private network. I reach it over Tailscale; it is not open to the internet.
- The token is compared in constant time, and the server refuses to start with a token shorter than 20 characters.
- Before exposing it anywhere else: add HTTPS and a signed request (HMAC).

## Run it

```
cp .env.example .env && chmod 600 .env    # put a long random token in it
mkdir -p data && sudo chown 1000:1000 data   # the container runs as user 1000
docker compose up -d
```

The phone app then posts to `http://<server>:8791/health/<token>`.

## Status

New. The first deliveries work; whether the phone keeps sending reliably in the background overnight is still being tested.
