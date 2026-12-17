# Spec: SMTP settings on the admin page

**Status:** Implemented for issue #110.

## Goal

Send to Kindle needs one mail account for the whole server (see
[kindle-delivery.md](kindle-delivery.md)). Until now, an admin could set that
account only with the `LIBRA_SMTP_*` environment variables. To change it, they
had to edit the environment and restart the server.

This feature lets an admin set the mail account on the admin page, in a new
**Settings** tab. The admin can also send a test email, to check the account
before a reader tries it.

## What is stored

These six settings go into the `setting` table, next to the librarian
settings (`app/instance_settings.py`):

| Key | Default | Notes |
|---|---|---|
| `smtp_host` | `null` | The mail server. Set means "use the stored account". |
| `smtp_port` | `587` | 1 to 65535. |
| `smtp_username` | `null` | Empty when the server needs no login. |
| `smtp_password` | `null` | A secret, like `llm_api_key`. Never shown again. |
| `smtp_from` | `null` | The sender address. Every reader must approve it on Amazon. |
| `smtp_starttls` | `true` | Upgrade the connection to TLS before the login. |

Two SMTP values stay in the environment only:
`LIBRA_SMTP_TIMEOUT_SECONDS` and `LIBRA_KINDLE_MAX_ATTACHMENT_BYTES`. A
household never needs to change them, and they are not part of the account.

The rules for a stored value:

- An empty string means "not set", the same as `null`. A form sends `""` for
  an empty field, so this rule keeps the form simple.
- `smtp_host` needs `smtp_from`. A stored host without a sender is refused,
  so a stored account is always complete.
- `smtp_from` must look like an email address: one `@`, no spaces.

## Which account is used

**Decided: the stored account wins. The environment is the fallback.** The
server uses one whole account, from one place:

1. If `smtp_host` is stored, the server uses the **stored** account: all six
   stored values, and nothing from the environment.
2. If not, and `LIBRA_SMTP_HOST` and `LIBRA_SMTP_FROM` are both set, the
   server uses the **environment** account, as before.
3. If neither, Kindle delivery is off. Sending answers `503`, as before.

The two sources are never mixed. A stored host never takes the password from
`LIBRA_SMTP_PASSWORD`. A mix would make a wrong login very hard to find.

Why this order:

- **Existing installs keep working with no change.** A new install stores
  `smtp_host = null`, so an install that uses the environment keeps using it.
  This includes Docker and Railway.
- **The admin page can always change the account.** If the environment won,
  the page would be read-only on every install that set `LIBRA_SMTP_*`, and a
  change would still need a restart.
- **The way back is one click.** "Use the environment" on the page clears the
  stored host. The server then uses the environment account again. The other
  stored values stay, so the admin can switch back.

The admin page shows which account is in use: the stored one, the
environment's, or none. `GET /api/settings` reports it as `smtp_in_use`, and
its `smtp_` fields are the values of that account. So when the environment
account is in use, the page shows its server, port, username, sender and
STARTTLS, and whether it has a password. With no account in use, the fields
are the stored values, which are empty on a new install.

**Open question: the whole account, or each field?** The rule above picks one
whole account. Another reading of "the page overrides the environment" is per
field: a field saved on the page wins, and a field left empty takes the
environment value. This spec keeps the whole account, for the reason above: a
mix makes a wrong login hard to find. The owner can still choose per field.

The account is read again for each send. A change takes effect at once, with
no restart.

## The password

`smtp_password` is a secret. It follows the same rules as `llm_api_key`:

- No response ever contains it. `GET /api/settings` has only
  `smtp_password_set: true | false`, for the account in use. With the
  environment account in use, it says whether `LIBRA_SMTP_PASSWORD` is set.
- No log line and no error message contains it.
- The CLI never takes it as an argument, so it is not kept in the shell
  history: `settings set smtp_password` asks for it with a hidden prompt.
- `PATCH` with `smtp_password: null` or `""` removes it.

It is stored as plain text in the database, like `llm_api_key`. So a backup
of the database file holds the password. An admin who does not want that can
keep using `LIBRA_SMTP_PASSWORD`, with no stored host. Encryption at rest
would need a key, and that key would live in the environment again, next to
the database. It gains little for a home server, so it is out of scope.

## API

`GET /api/settings` and `PATCH /api/settings` (admin only) carry the new
fields:

```json
{
  "librarian_enabled": false,
  "llm_model": "deepseek-v4-pro",
  "llm_api_key_set": false,
  "smtp_host": "smtp.gmail.com",
  "smtp_port": 587,
  "smtp_username": "libra@gmail.com",
  "smtp_password_set": true,
  "smtp_from": "libra@gmail.com",
  "smtp_starttls": true,
  "smtp_in_use": "settings"
}
```

`smtp_in_use` is `"settings"`, `"environment"` or `null`. The other `smtp_`
fields are the account in use (see above). `PATCH` takes the same keys, with
`smtp_password` in place of `smtp_password_set`, and changes only the keys
sent. It always stores the values sent, never the environment's. Its answer
has the same shape as `GET`. A refused value is `422`, and nothing is stored.

`POST /api/settings/test-email` (admin only) sends a short email with the
account in use:

- Body: `{"to": "someone@example.com"}`.
- `202` with `{"sent_to": "...", "attempted_at": "..."}` when the mail
  server accepted it. Like Send to Kindle, this does not promise the email
  arrived.
- `503` when no account is in use. `502` when the mail server refused the
  login or could not be reached, with the same short messages as Send to
  Kindle. `422` when `to` is not an email address.

The test uses the **saved** settings, not the values typed in the form. The
page asks the admin to save first. So a test that passes proves the account
the readers will use.

The email goes to an address the admin types. The page fills in the sender
address, because sending to yourself is the simplest check. Sending the test
to a Kindle address is a bad idea: Amazon drops a mail with no book in it.

## The admin page

A third tab, **Settings**, after Users and Maintenance, at `/admin/settings`.
It has one section today: **Send to Kindle email**.

- A line that says which account is in use.
- The form: server, port, username, password, sender address, and a
  STARTTLS checkbox. It is filled with the account in use, saved or from the
  environment, and empty when there is none. The password field is always
  empty. Under it, the page says whether a password is set, and where: saved
  on the page, or in `LIBRA_SMTP_PASSWORD`. An empty password field on save
  keeps the saved password. **Remove password** removes it, and shows only
  for a saved password.
- **Save** sends the form. It stores the values on the page, so the page's
  account is then in use. **Use the environment** clears the stored server,
  and shows only when the page's account is in use. The form then shows the
  environment account again.
- **The environment password is not copied.** The page never gets the value
  of `LIBRA_SMTP_PASSWORD`. So when the environment account is in use and has
  a password, Save asks the admin to type the password. Without this rule,
  the account saved on the page would have no password, and its login would
  fail.
- **Send a test email**: an address field and a button. The button is off
  while the form has changes that are not saved, or when no account is in use.
  The result shows under the button, as text a screen reader reads out (a
  `role="status"` element).

After a save, an empty test address takes the new sender address, so a first
account can be tested at once.

The client does not read `kindle_sender` today, so a save does not ask for
`/api/auth/me` again.

## Out of scope

- The upload size cap and the other environment settings. Issue #110 named
  the upload cap too. It stays in the environment for now.
- Encryption of the stored password (see above).
- The librarian settings on the page. The client on `main` has no librarian
  yet, so the tab shows only the email section.
- A test with values that are not saved yet.

## Tests

Backend (`tests/test_smtp_settings.py`):

- Each of the three cases in "Which account is used", and that the two
  sources are never mixed.
- A stored host without a sender is refused, and nothing is stored.
- The `smtp_` fields of `GET /api/settings` show the environment account
  while it is in use (with `smtp_password_set` for `LIBRA_SMTP_PASSWORD`),
  and the stored values when no account is in use.
- No response from the new endpoints contains the password.
- The test email goes through the injected mailer, to the address given,
  from the account in use; `503` with no account; `502` when the mailer
  fails; `403` for a reader.
- The CLI asks for `smtp_password` with a prompt and refuses it as an
  argument, and stores `smtp_port` as a number. (These two are in
  `tests/test_instance_settings.py`, next to the other CLI tests.)

Client: the fake API keeps the stored settings and applies the same rules
(the host needs a sender, the stored account wins, the password never comes
back, the test needs an account). The screen tests
(`AdminSettingsScreen.test.tsx`) check what is on screen after each action.
`e2e/admin-settings.spec.ts` runs the tab against a real backend: it saves a
mail server on `mail.invalid`, a name that never resolves, so the test email
reaches `smtplib` and fails at once with "The mail server could not be
reached".
