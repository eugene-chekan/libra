# libra user guide

libra keeps a shared library of ebooks for a household or a small group. Everyone sees the same
books. Your shelves, your ratings, your reading progress and your notes are your own.

libra works in a web browser, on a computer or a phone. The menu on the left is the **sidebar**.
The arrow at its top makes it narrow or wide again. When it is narrow, point at an icon to see
its name.

## Signing in

There is no way to make your own account. An admin makes it and gives you a username and a
password.

- To sign out, open the menu under your name at the bottom of the sidebar and choose
  **Sign Out**.
- After 10 failed sign-ins within 15 minutes, libra refuses new attempts for a while, up to 15
  minutes. Wait, then try again with the right password.
- To change your password, open your profile page, described below. If you forgot it, ask an
  admin. They can set a new one for you.

## Your profile

Open the menu under your name at the bottom of the sidebar and choose **Profile**. The page shows:

- **Account:** your username, your role, and since when you have the account.
- **Reading:** how many books you finished, how many you are reading, and how many notes you
  wrote. Only you see these numbers.
- **Kindle email:** the address of your Kindle. See Send to Kindle below.
- **Password:** type your current password, then the new one twice. Your other devices are signed
  out, and this one stays signed in.

## Adding books

libra takes books as **EPUB** files, the most common ebook format.

1. Press **Add Book** at the bottom of the sidebar.
2. Drag one or more `.epub` files into the window, or click it to choose them.
3. Choose a shelf for them if you like, then confirm.

libra adds the files one at a time and shows what happened to each one. A file that is already in
the library is not added again: it says **Already in your library**.

libra reads the title, the author, the cover and the description from the file itself. If
something is wrong, an admin can correct it with **Edit Book**.

## Finding a book

The **Library** page shows every book. Type in the search box at the top:

- A word from a title or an author's name finds those books.
- `#` and a tag name, such as `#sci-fi`, finds the books with that tag.
- You can mix them: `dune #sci-fi`.

You can also choose a shelf or a tag in the sidebar. The page then says **Filtered by:** and what
it is filtered by.

## A book's page

Click a book to open its page. There you can:

- **Rate it** with the stars. The rating is yours; others have their own.
- **Add a tag** with **Add Tag**.
- **See your progress**, under **Reading progress**.
- **Read it**: **Start Reading**, **Continue Reading** or **Read Again**, depending on how far you
  are.
- **Download** the EPUB file, to keep it or to read it in another app.
- **Send it to your Kindle**, as described under Send to Kindle below.
- **Put it on a shelf** with **Move to Shelf**.
- **Write notes** at the bottom of the page.

Click the cover to see it larger.

## Reading

**Start Reading** opens the book in the browser. To turn a page:

- Press **→**, **Space** or **Page Down** for the next page, and **←** or **Page Up** for the
  previous one.
- Or tap or click the right third of the page for the next page, and the left third for the
  previous one.

At the top of the reader:

- **Contents** lists the chapters. Choose one to go there.
- **Text size** and **Page width** change how the page looks. libra remembers them on this device.

libra saves where you stopped. Next time, **Continue Reading** takes you back there, on any device.
When a link inside the book takes you somewhere else, **Back to where you were** takes you back.

## Shelves

A shelf is your own way to sort the library, such as "Reading Now" or "Someday". A book can sit on
one of your shelves at a time. Someone else can put the same book on a different shelf of theirs.

To make, rename, sort or delete shelves, choose **Manage Shelves** in the sidebar's Shelves section.

- Drag a shelf, or use its arrows, to change the order.
- Turn on **Visible to other readers** to share a shelf. Others can then see it, and your progress
  on its books, but they cannot change it.
- Deleting a shelf does not delete its books. They stay in the library.

The **Shelves** page shows your shelves with their books, and under **Shared with you** the shelves
others have shared.

## Tags

A tag is a short label on a book, such as `sci-fi` or `lent-out`. There are two kinds:

- **Mine:** tags only you can see.
- **Shared with everyone:** tags an admin made for the whole library.

To make, rename or delete your own tags, choose **Manage Tags** in the sidebar's Tags section. A
tag name cannot have a space in it: write `lent-out`, not `lent out`. Deleting a tag removes it
from every book; the books stay.

## Notes

Notes are private. Nobody else can read them, not even an admin. Write one in the box under
**Add a note…** on a book's page.

## Send to Kindle

libra can email a book to your Kindle. You set this up once.

1. **Find your Kindle's email address.** On Amazon, go to **Account & Lists → Manage Your Content
   and Devices → Preferences → Personal Document Settings**. Each Kindle has an address that ends
   in `@kindle.com`.
2. **Give it to libra.** Open the menu under your name at the bottom of the sidebar, choose
   **Profile**, enter the address under **Kindle email** and save.
3. **Approve libra's sender address.** The same place on your profile shows the address libra
   sends from, in bold. On the same Amazon page, add it under **Approved Personal Document E-mail
   List**. If it says libra has no sender address yet, ask your admin to set up email.

Then press **Send to Kindle** on a book's page. Under the button, libra shows when you last sent
that book.

> **If nothing arrives,** the sender address is almost always not approved. Amazon drops mail from
> an address that is not on your list, and it tells nobody. libra can only see that the email was
> sent, not that it arrived.

A book over about 50 MB is too large for Amazon to accept. Download it and copy it to the Kindle
with a cable instead.

## The librarian

**Librarian** in the sidebar opens a chat about your library. It is still being built. While it
says **NOT CONNECTED**, its answers are placeholders.

## For admins

An admin sees **Admin** in the sidebar and the word **Admin** under their name. Admins can also
use **Edit Book** and **Delete Book** on a book's page, and make tags that are shared with
everyone.

### Users

**Admin → Users** lists every account.

- **Add a user** with a username and a password. Tick **Administrator** to make them an admin.
- **Change a user**: their password, or whether they are an admin. Leave the password empty to
  keep the current one. A new password signs the user out on every device. Your own password is on
  your profile page.
- **Delete a user.** Their shelves, tags, notes and progress go. The books they added stay in the
  library. You cannot delete your own account.

### Settings: email for Send to Kindle

**Admin → Settings** holds the email account libra sends books with. Under **Send with**, choose
one:

- **SMTP:** a mail server, such as a Gmail account with an app password. Fill in the mail server,
  port, username, password and sender address.
- **Resend:** a service that sends email over the web, for a host that blocks mail servers. Fill in
  the API key and a sender address on a domain you have verified in Resend.

Press **Save**, then **Send test email** to check it. Each field shows whether it is saved here or
comes from the server's settings. A password or a key is never shown again, only whether one is
set.

Every reader must approve the sender address on Amazon. libra shows it to them on their
**Profile** page. Use an address made only for libra, not your personal one.

### Events

**Admin → Events** shows who did what, newest first:

- who signed in and out, and sign-ins that failed;
- books added, edited and deleted;
- accounts created, changed and deleted, and new passwords;
- changes to the settings, test emails, and maintenance;
- that somebody sent a book to their Kindle, but not which book.

It does not show what people read, rate, shelve or write in their notes, or what they ask the
librarian. Each entry is deleted after 90 days.

### Maintenance

**Admin → Maintenance** shows how many books, users, shelves, tags and notes there are, and the
space the books take. It also finds problems and clears them:

- **Files with no book:** files left on disk by an upload that did not finish. You can delete them.
- **Books with no file:** books whose file is missing. A reader sees "this book's file is
  missing" when they try to open one.
- **Expired sessions:** old sign-ins. Clearing them only frees space.
- **Reclaim space:** asks the database to shrink its file after a lot was deleted.
