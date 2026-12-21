# Security hardening

**Status:** Implemented 2026-12-20, on the branch `fix/security-hardening`.
The proxy secret (#312) was added on 2026-12-21.

## Why

On 2026-12-20 the production logs on `mylibra.net` showed scanners within an
hour of the domain going live: `GET /.git/HEAD`, crawlers asking for
`/robots.txt`. A check of the live site found four gaps:

1. Nothing limited sign-in attempts, and the first admin is called `admin`.
2. Every request in the log came from a Railway proxy address, `100.64.x.x`.
   The log could not tell one visitor from another.
3. No browser security headers. Another site could show the app in a frame
   and trick a click (clickjacking).
4. The API docs were public: `/docs`, `/redoc`, `/openapi.json`.

## What changed

**The visitor's address.** `LIBRA_CLIENT_IP_HEADER` names the header a proxy
writes the visitor's address in. Behind Cloudflare it is `CF-Connecting-IP`.
`app/http_security.py` `TrustedProxyMiddleware` puts that address in the ASGI
scope, so the routes and uvicorn's access log both see it. A value that is not
an IP address is ignored. Any client can send the header, so it is set only
where every request passes through the proxy. It is off by default.

**The proxy secret.** Railway's servers also answer a request for
`mylibra.net` that is sent to them directly, without Cloudflare (checked
2026-12-20 with `curl --resolve`). Such a request skips the Cloudflare rule,
and it can carry any `CF-Connecting-IP`, so it gets past the address limit.
`LIBRA_PROXY_SECRET` closes this. Cloudflare sets the header
`X-Libra-Proxy-Secret` on every request, over any value the visitor sent, and
`TrustedProxyMiddleware` compares it with the setting. A request without the
right value gets `403`.

- **Why refuse, and not only ignore the address header?** A request that is
  only ignored still skips the Cloudflare rule. The cost of refusing: a
  missing or wrong Cloudflare rule closes the whole site. So the rule is made
  first, and the variable second (steps in `docs/self-hosting.md`).
- **`/health` answers without the secret**, because Railway's health check
  does not come through Cloudflare. Its address header is still ignored then.
- **Off by default.** An installation with no proxy is not affected.

**The sign-in limit.** `app/login_throttle.py` counts failed sign-ins in
memory, over 15 minutes: 10 per address, and 20 per username from any
address. At the limit, `POST /api/auth/login` answers `429` with
`Retry-After`, and it does not check the password at all. The username limit
is the higher one, so one guesser alone cannot lock a reader out; it is there
for guesses spread over many addresses. A successful sign-in clears the
username's count, not the address's. The app runs as one process, so a count
in memory is enough; a restart clears it.

The sign-in screen shows the server's message for a `429`, instead of
"Incorrect username or password".

**Security headers.** `SecurityHeadersMiddleware` adds these to every answer
that does not set its own:

| Header | Value | What it does |
|---|---|---|
| `X-Content-Type-Options` | `nosniff` | The browser trusts the declared file type and does not guess |
| `X-Frame-Options` | `SAMEORIGIN` | Only the app's own pages may show it in a frame |
| `Content-Security-Policy` | `frame-ancestors 'self'` | The same rule, in the newer form |
| `Referrer-Policy` | `same-origin` | Other sites never see the app's addresses |
| `Strict-Transport-Security` | `max-age=31536000` | Only with `LIBRA_SESSION_COOKIE_SECURE=true`: use HTTPS only, for a year |

`SAMEORIGIN` and not `DENY`, because the reader shows book pages in frames.
A full content security policy is left out: the reader's frames and styles
need a careful one, and a wrong one breaks reading.

**API docs.** Off by default. `LIBRA_API_DOCS=true` turns them on, for
development.

**robots.txt.** `/robots.txt` asks every crawler to stay out. It does not stop
a scanner, but it keeps the sign-in page out of search results.

## Outside the code

- A Cloudflare rate limiting rule, "Limit sign-in attempts", added
  2026-12-20: more than 5 `POST /api/auth/login` from one address in 10
  seconds are blocked for 10 seconds. The free plan allows one rule with a
  10-second period, so the limit in the app is still the real one. A test on
  prod got `401` five times, then `429` twice, then `401` again after 12
  seconds. Cloudflare's `429` is an HTML page, so the client says
  "Too many attempts. Wait a moment and try again." for a `429` with no
  message of its own (`web/src/api/errors.ts`).
- The proxy secret needs a Cloudflare Transform Rule and the variable
  `LIBRA_PROXY_SECRET` in Railway's `production` environment. The code does
  nothing on `mylibra.net` until both exist.
