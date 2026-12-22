# Install libra

This page puts libra on your own computer or home server. You need no programming tools, only
Docker, and one small file.

libra then works on every device in your home network. To reach it from anywhere on the internet,
follow [libra on the internet](railway.md) instead.

## Install

**1. Install Docker.** Docker runs an app together with everything the app needs. On Windows and
Mac, install [Docker Desktop](https://docs.docker.com/get-started/get-docker/) and start it. On
Linux, install [Docker Engine](https://docs.docker.com/engine/install/). A Raspberry Pi or a NAS
works too, if its system is 64-bit.

**2. Make a folder** named `libra`. In it, save this text as a file named `compose.yaml`:

```yaml
name: libra

services:
  libra:
    image: ghcr.io/eugene-chekan/libra:0.2
    ports:
      - "8000:8000"
    volumes:
      - libra_data:/app/data
    environment:
      LIBRA_DATABASE_URL: "sqlite:////app/data/libra.db"
      LIBRA_LIBRARY_DIR: "/app/data/library"
      LIBRA_ADMIN_PASSWORD: "change-this-password"
    restart: unless-stopped

volumes:
  libra_data:
```

Change `change-this-password` to your own password. Keep the quotes, and do not use `$`, `"` or
`\` in it.

**3. Start libra.** Open a terminal in that folder and run:

```bash
docker compose up -d
```

The first start downloads libra, so it takes a few minutes.

**4. Sign in.** Open <http://localhost:8000>. The username is `admin`, and the password is the one
from the file.

That is all. libra starts again by itself when Docker starts. The password in the file is used only
once, to make the first account, so you can now delete that line.

## Next steps

**Open it on your phone.** The phone must be on the same network. Find the address of the computer
that runs libra: `ipconfig` shows it on Windows, `hostname -I` on Linux, and **System Settings →
Network** on a Mac. Then open `http://<address>:8000`, for example `http://192.168.1.6:8000`.

**Add your family.** Nobody can sign up on their own. Make an account for each person under
**Admin → Users**.

**Send books to a Kindle.** libra needs an email account to send from. Use one made only for
libra, not your personal one. With Gmail:

1. Turn on 2-Step Verification for that account, and make an
   [app password](https://support.google.com/accounts/answer/185833).
2. In libra, open **Admin → Settings**. Under **Send with**, choose **SMTP**. Fill in the mail
   server `smtp.gmail.com`, the port `587`, the Gmail address as the username and as the sender
   address, and the app password.
3. Press **Save**, then **Send test email**.
4. Each reader now does the steps in [Send to Kindle](user-guide.md#send-to-kindle). Amazon
   silently drops books from an address that the reader did not approve.

The [user guide](user-guide.md) explains the rest of the app. It is also in the app, under
**Help**.

## Look after it

Run these commands in the folder with `compose.yaml`.

### Update

[Make a backup](#back-up) first. Then:

```bash
docker compose pull
docker compose up -d
```

The tag `0.2` in the file brings you every fix of version 0.2. To move to a newer version, such as
0.3, read its [release notes](https://github.com/eugene-chekan/libra/releases), change the tag, and
run the same two commands. An older version may not work with a database that a newer one has
opened, so keep the backup until you see that all is well.

### Back up

The books and the database are in one Docker volume, a storage place that Docker manages. Copy it
to a folder named `backup`:

```bash
docker compose stop
docker compose cp libra:/app/data ./backup
docker compose start
```

If there is already a folder named `backup`, rename it first. Keep the copy on another disk, and
keep it private: it holds the passwords for the email account.

### Restore

> **This deletes the books and accounts that are in libra now**, and puts the backup in their
> place.

```bash
docker compose down --volumes
docker compose create
docker compose cp ./backup/. libra:/app/data
docker compose run --rm --user root libra true
docker compose up -d
```

The fourth command makes libra the owner of the copied files. To move to a new computer, copy
`compose.yaml` and the `backup` folder there, and run the same commands.

### Forgotten password

An admin can set a new password for anybody under **Admin → Users**. If the only admin forgot
theirs, run this. It asks for the new password twice:

```bash
docker compose exec libra python -m app.cli reset-password --username admin
```

### Stop or remove

`docker compose stop` stops libra, and `docker compose start` starts it again.
`docker compose down` removes the app and keeps your books. `docker compose down --volumes`
deletes the books too.

## If something goes wrong

Look at what libra says first:

```bash
docker compose logs --tail 50
```

| What you see | What to do |
|---|---|
| `port is already allocated`, or a similar error about port 8000 | Another program uses that port. Change `"8000:8000"` to `"8080:8000"`, run `docker compose up -d`, and open port 8080 |
| The page opens on the computer, but not on the phone | Check that both are on the same network, and that the computer's firewall allows port 8000 |
| The password in the file does not work | It counts only for the first start. Set a new one, see [Forgotten password](#forgotten-password) |
| `Too many failed sign-ins` | After too many wrong passwords, libra waits up to 15 minutes. `docker compose restart` ends the wait |
| `does not belong to libra` in the log | Run `docker compose run --rm --user root libra true`, then `docker compose up -d` |
| A book was sent, but it is not on the Kindle | The reader has not approved the sender address on Amazon, see [Send to Kindle](user-guide.md#send-to-kindle) |

Something else? [Open an issue](https://github.com/eugene-chekan/libra/issues) with the lines from
the log.

## More

- [Settings](configuration.md): every setting, logs, and running behind your own HTTPS server.
- [libra on the internet](railway.md): Railway, Cloudflare and Resend, step by step.
