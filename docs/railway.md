# libra on the internet

This guide puts libra on a rented server, so you can open it from anywhere, at your own address.
For use only at home, the [normal install](self-hosting.md) is easier and free.

It uses three services:

| Service | What it does | Price in December 2026 |
|---|---|---|
| [Railway](https://railway.com) | Runs libra and stores the books | Hobby plan, from $5 a month |
| [Cloudflare](https://www.cloudflare.com) | Sells you the address (a domain), and stands in front of libra | Free plan; a `.com` or `.net` domain is about $10–15 a year |
| [Resend](https://resend.com) | Sends books to Kindles | Free up to 100 emails a day |

```
you ──► Cloudflare ──► Railway (libra) ──► Resend ──► your Kindle
```

The parts build on each other. **After part 1, libra already works**, at an address that Railway
gives you. Parts 2 and 3 give it your own address and protect it. Part 4 adds Send to Kindle, and
needs the domain from part 2.

## Part 1: run libra on Railway

1. Make a new project on Railway. Press **+ New**, choose **Docker Image**, and enter
   `ghcr.io/eugene-chekan/libra:0.2`.
2. Open the new service, then **Variables**, and add these:

   | Variable | Value | Why |
   |---|---|---|
   | `LIBRA_ADMIN_PASSWORD` | a long password you choose | Makes the first account, `admin` |
   | `LIBRA_DATABASE_URL` | `sqlite:////app/data/libra.db` | Keeps the database on the volume |
   | `LIBRA_LIBRARY_DIR` | `/app/data/library` | Keeps the books on the volume |
   | `LIBRA_SESSION_COOKIE_SECURE` | `true` | The sign-in works only over HTTPS, the encrypted form of HTTP |
   | `PORT` | `8000` | Tells Railway where libra listens |
   | `RAILWAY_RUN_UID` | `0` | Lets libra write to the volume. The server itself does not run as root |

3. Add a **volume** to the service, with the mount path `/app/data`. A volume is storage that stays
   when the app is replaced. **Without it, every update deletes your books.**
4. In **Settings → Deploy**, set the healthcheck path to `/health`. Railway then switches to a new
   version only when it answers.
5. In **Settings → Networking**, press **Generate Domain**, with port `8000`.
6. Deploy the changes. Open the address from step 5 and sign in as `admin`.

Use a strong password for every account: anybody on the internet can open the sign-in page. libra
refuses more sign-ins for 15 minutes after 10 wrong passwords from one address.

## Part 2: your own address, with Cloudflare

1. In Cloudflare, buy a domain, or move the DNS of one you own there. DNS is the list that says
   which server a name belongs to. The examples below use `example.com`.
2. In Railway, open **Settings → Networking → + Custom Domain** and enter `example.com`, with port
   `8000`. Railway shows two DNS records: a `CNAME` and a `TXT`.
3. In Cloudflare, open the domain, then **DNS**, and add both records as Railway shows them. For
   the `CNAME`, the name `@` means the domain itself. Leave **Proxy status** on (the orange cloud).
4. In Cloudflare, open **SSL/TLS → Overview** and set the mode to **Full**. Railway says that
   **Full (strict)** does not work with it.
5. In **SSL/TLS → Edge Certificates**, turn on **Always Use HTTPS**.
6. Wait until Railway shows that the domain is verified. Then open `https://example.com`.

If Railway stays at "validating challenges", turn the orange cloud off, wait for the green check
mark in Railway, and turn it on again.

Cloudflare's free plan refuses an upload over 100 MB.

## Part 3: let requests in only through Cloudflare

Somebody can still go around Cloudflare and send a request straight to Railway. This part stops
that. Cloudflare adds a secret to every request, and libra refuses a request without it.

**Keep this order.** If you do step 3 before step 2, the whole site answers `403` (refused).

1. Make a long random value, for example with a password manager: 40 or more letters and digits.
2. In Cloudflare, open the domain, then **Rules → Overview → Create rule → Request Header Transform
   Rule**. Choose **All incoming requests**, then **Set static**. The header name is
   `X-Libra-Proxy-Secret`, and the value is your random value. Press **Deploy**.
3. In Railway, add two variables and deploy:

   | Variable | Value | Why |
   |---|---|---|
   | `LIBRA_PROXY_SECRET` | the same random value | Refuses a request without the secret |
   | `LIBRA_CLIENT_IP_HEADER` | `CF-Connecting-IP` | Shows libra the visitor's real address, so the sign-in limit counts each visitor apart |

4. Check it. `https://example.com` opens as before, and the address from part 1, which ends in
   `.up.railway.app`, answers `403`.

If your site answers `403` too, remove `LIBRA_PROXY_SECRET`, deploy, and check the rule in
Cloudflare.

## Part 4: Send to Kindle, with Resend

Railway blocks normal email (SMTP) on its Hobby plan. Resend sends email over HTTPS, so it works.

1. In Resend, open **Domains** and add `example.com`. Press **Sign in to Cloudflare**, and Resend
   adds its DNS records for you. Wait until the domain is verified.
2. In **API Keys**, create a key with the permission **Sending access**. Copy it: Resend shows it
   only once.
3. In libra, open **Admin → Settings**. Under **Send with**, choose **Resend**. Paste the key, and
   set a sender address on your domain, such as `libra@example.com`. The mailbox does not have to
   exist.
4. Press **Save**, then **Send test email**.
5. Each reader now does the steps in [Send to Kindle](user-guide.md#send-to-kindle).

## Look after it

**Update.** In the service, open **Settings → Source → Configure Auto Updates**, and Railway
installs new versions by itself. Or leave that off, and update there by hand when Railway shows a
new version. Make a backup before you move to a new minor version, such as 0.3.

**Back up.** Railway can back up a volume: open the volume and look for **Backups**. Its price page
lists backups under the Pro plan, so check what your plan has. On any plan, the
[Railway CLI](https://docs.railway.com/cli), a program for the terminal, can copy the files to your
computer: see [`railway volume`](https://docs.railway.com/cli/volume). A backup also holds the
Resend key, so keep it private.

**Forgotten password.** If the only admin forgot theirs, connect to the running service with
[`railway ssh`](https://docs.railway.com/cli/ssh) and run:

```bash
python -m app.cli reset-password --username admin
```

**Logs** are in the service, under **Deployments**. [Settings](configuration.md#logs) explains them.
