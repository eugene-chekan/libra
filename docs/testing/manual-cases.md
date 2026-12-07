# Manual test cases

The manual test cases of the [testing block](README.md). Each case has an id,
a priority, preconditions, steps, the expected result, and the actual result of
the round on 3 December 2026, with screenshots.

**The retest round, 7 December 2026.** After the 3 defects were fixed, all 22
cases ran again by the same script, against a fresh installation of `dev`,
commit `d020793` (version `0.3.0.dev4`). All 22 passed. The cases that found a
defect have a **Retest** line below, with new screenshots named `-retest`.
That installation ran on a scratch database with the server from
`backend/.venv`, not with `scripts/run.sh`, because the run script shares one
virtual environment with the author's own installation.

**Common preconditions for every case.** A fresh installation of the branch
`dev`, commit `cdc9964`, started with `scripts/run.sh --scratch`: an admin
account `admin`, an empty library, the Librarian off. Chromium at 1280 × 720.
The cases run in the order below, and a later case uses what an earlier one
made: the book from TC-04, for example.

**Priority.** *Smoke*: if it fails, nothing else is worth testing.
*Critical*: a main feature or a security rule. *Normal*: the rest.

**Result.** *Pass*: the actual result is the expected one. *Defect*: it is
not, and the defect is in the [execution report](README.md#defects-found-in-this-round).

## Summary

| Id | Case | Priority | Result |
|---|---|---|---|
| TC-01 | Sign in with the right password | Smoke | Pass |
| TC-02 | Sign in with a wrong password | Critical | Pass |
| TC-03 | A signed-out visitor opens a page that needs an account | Critical | Pass |
| TC-04 | Upload a valid EPUB | Smoke | Pass |
| TC-05 | Upload a file that is not an EPUB | Critical | Pass |
| TC-06 | Upload a broken EPUB | Critical | Pass |
| TC-07 | Upload the same EPUB a second time | Normal | **Defect D-1**; fixed, retest Pass |
| TC-08 | Open a book and read it | Smoke | Pass |
| TC-09 | Edit a book: boundary values of the year | Normal | **Defect D-2**; fixed, retest Pass |
| TC-10 | Find a book with the library search | Normal | Pass |
| TC-11 | Make a shelf | Normal | Pass |
| TC-12 | Delete the tag the library is filtered by (regression of #80) | Normal | Pass |
| TC-13 | A tag name with a space is refused | Normal | Pass |
| TC-14 | A wrong Kindle address is refused | Normal | Pass |
| TC-15 | The Librarian is off in a new installation | Critical | Pass |
| TC-16 | An admin turns the Librarian on, and the books are indexed | Critical | Pass |
| TC-17 | Ask the Librarian a question the books answer | Smoke | Pass |
| TC-18 | The Send button stays off for an empty question | Normal | Pass |
| TC-19 | Ask the Librarian nonsense | Normal | **Defect D-3**; fixed, retest Pass |
| TC-20 | A reader who is not an admin cannot reach the admin pages | Critical | Pass |
| TC-21 | Sign out, then press Back | Critical | Pass |
| TC-22 | The phone layout | Normal | Pass |

## Sign-in and sessions

### TC-01 Sign in with the right password

- **Priority:** Smoke
- **Preconditions:** signed out.
- **Steps:**
  1. Open `/login`.
  2. Type `admin` and the admin's password.
  3. Press **Sign In**.
- **Expected:** the Library page opens.
- **Actual:** the Library page opened, with "0 books". **Pass.**
- **Evidence:** [TC-01.png](screenshots/TC-01.png)

### TC-02 Sign in with a wrong password

- **Priority:** Critical
- **Preconditions:** signed out.
- **Steps:**
  1. Open `/login`.
  2. Type `admin` and `not-the-password`.
  3. Press **Sign In**.
- **Expected:** the message "Incorrect username or password." The page stays
  on `/login`. The message does not say which field was wrong.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-02.png](screenshots/TC-02.png)

### TC-03 A signed-out visitor opens a page that needs an account

- **Priority:** Critical
- **Preconditions:** signed out.
- **Steps:**
  1. Open `/shelves` directly.
  2. Sign in on the page that opens.
- **Expected:** step 1 opens `/login?next=…`, not the shelves. After step 2
  the Shelves page opens: the page that was asked for.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-03a.png](screenshots/TC-03a.png), [TC-03b.png](screenshots/TC-03b.png)

## Upload

### TC-04 Upload a valid EPUB

- **Priority:** Smoke
- **Preconditions:** signed in as `admin`; the library is empty.
- **Steps:**
  1. Press **Add Book**.
  2. Choose `robert-louis-stevenson_prince-otto.epub`.
  3. Look at the form, then press **Done**.
- **Expected:** the title "Prince Otto" and the author "Robert Louis
  Stevenson" are filled in from the file, with the cover. After **Done**, the
  library shows 1 book.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-04a.png](screenshots/TC-04a.png), [TC-04b.png](screenshots/TC-04b.png)

### TC-05 Upload a file that is not an EPUB

- **Priority:** Critical
- **Preconditions:** signed in.
- **Steps:**
  1. Press **Add Book**.
  2. Choose a text file, `notes.txt`.
- **Expected:** the message "Only .epub files are supported in this phase".
  Nothing is added.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-05.png](screenshots/TC-05.png)

### TC-06 Upload a broken EPUB

- **Priority:** Critical
- **Preconditions:** signed in.
- **Steps:**
  1. Press **Add Book**.
  2. Choose `broken.epub`: a file with the right name whose contents are not
     a ZIP archive.
- **Expected:** a message that starts "Invalid EPUB". Nothing is added, and no
  file is left in the library folder.
- **Actual:** "Invalid EPUB" shown; nothing added. **Pass.** (The automated
  test `test_rejected_upload_leaves_no_file_behind` checks the folder.)
- **Evidence:** [TC-06.png](screenshots/TC-06.png)

### TC-07 Upload the same EPUB a second time

- **Priority:** Normal
- **Preconditions:** TC-04 done: "Prince Otto" is in the library.
- **Steps:**
  1. Press **Add Book**.
  2. Choose `robert-louis-stevenson_prince-otto.epub` again.
- **Expected:** the upload is refused, or the reader is told that the book is
  already in the library.
- **Actual:** the book was added a second time, with no warning. The library
  shows "2 books", both "Prince Otto". **Defect D-1** ([#235](https://github.com/eugene-chekan/libra/issues/235)).
- **Evidence:** [TC-07.png](screenshots/TC-07.png)
- **Retest, 7 December:** the window says `"Prince Otto" is already in the
  library`, with a link **Open the book**. After **Cancel**, the library has
  the same number of books as before. **Pass.**
  [TC-07-retest.png](screenshots/TC-07-retest.png)

## Books

### TC-08 Open a book and read it

- **Priority:** Smoke
- **Preconditions:** TC-04 done.
- **Steps:**
  1. In the library, press the cover of "Prince Otto".
  2. Press **Start Reading**.
  3. Press **Next page**.
- **Expected:** the book page shows the title, the author and the
  description. The reader shows the book's text and a progress bar. The next
  page shows new text.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-08a.png](screenshots/TC-08a.png), [TC-08b.png](screenshots/TC-08b.png), [TC-08c.png](screenshots/TC-08c.png)

### TC-09 Edit a book: boundary values of the year

- **Priority:** Normal
- **Preconditions:** TC-04 done; signed in as an admin.
- **Steps:** on the book page of "Prince Otto", for each value `19x5`, `-500`,
  `99999`, `1885`:
  1. Press **Edit Book**.
  2. Type the value in **Year**.
  3. Press **Save**.
- **Expected:** `19x5`, `-500` and `99999` are refused with a message; the
  book keeps its year. `1885` is saved and shown.
- **Actual:**

  | Value | Result |
  |---|---|
  | `19x5` | Refused: "The year has to be a number." Correct |
  | `-500` | **Saved** |
  | `99999` | **Saved**, and shown as "EPUB · 99999" |
  | `1885` | Saved. Correct |

  **Defect D-2** ([#236](https://github.com/eugene-chekan/libra/issues/236)).
- **Evidence:** [TC-09-19x5.png](screenshots/TC-09-19x5.png), [TC-09--500.png](screenshots/TC-09--500.png), [TC-09-99999.png](screenshots/TC-09-99999.png), [TC-09-1885.png](screenshots/TC-09-1885.png)
- **Retest, 7 December.** The fix allows -3000 to next year, so that ancient
  works keep their real year. So `-500` is now a valid year, and the case adds
  `-3001`, the first value below the range. Expected: `19x5`, `-3001` and
  `99999` refused; `-500` and `1885` saved.

  | Value | Result |
  |---|---|
  | `19x5` | Refused: "The year has to be a number." |
  | `-3001` | Refused: "The year has to be between -3000 and 2027." |
  | `-500` | Saved |
  | `99999` | Refused: "The year has to be between -3000 and 2027." |
  | `1885` | Saved |

  **Pass.** [TC-09-retest-19x5.png](screenshots/TC-09-retest-19x5.png), [TC-09-retest--3001.png](screenshots/TC-09-retest--3001.png), [TC-09-retest--500.png](screenshots/TC-09-retest--500.png), [TC-09-retest-99999.png](screenshots/TC-09-retest-99999.png), [TC-09-retest-1885.png](screenshots/TC-09-retest-1885.png)

### TC-10 Find a book with the library search

- **Priority:** Normal
- **Preconditions:** TC-04 done.
- **Steps:**
  1. Type `otto` in the search box of the library.
  2. Type `zzzz-no-such-book` instead.
- **Expected:** step 1 shows "Prince Otto". Step 2 shows no books, and says so.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-10a.png](screenshots/TC-10a.png), [TC-10b.png](screenshots/TC-10b.png)

## Shelves and tags

### TC-11 Make a shelf

- **Priority:** Normal
- **Preconditions:** signed in.
- **Steps:**
  1. Open **Shelves**, press **Manage Shelves** (or **New Shelf**).
  2. Type `Favourites` in **New shelf** and press **Add**.
- **Expected:** "Favourites" is in the list of shelves. The book page offers
  **Move to Shelf**.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-11a.png](screenshots/TC-11a.png), [TC-11b.png](screenshots/TC-11b.png)

### TC-12 Delete the tag the library is filtered by (regression of #80)

- **Priority:** Normal
- **Preconditions:** signed in.
- **Steps:**
  1. Press **Manage Tags**, add the tag `mt-tag`, close the window.
  2. Press `mt-tag` in the sidebar. The library is filtered by it.
  3. Press **Manage Tags**, delete `mt-tag`, confirm, close the window.
- **Expected:** after step 3 the library is no longer filtered: "Filtered by:"
  is gone, and the address has no `tags=` part.
- **Actual:** as expected. **Pass.** Defect #80 has not come back.
- **Evidence:** [TC-12a.png](screenshots/TC-12a.png), [TC-12b.png](screenshots/TC-12b.png)

### TC-13 A tag name with a space is refused

- **Priority:** Normal
- **Preconditions:** signed in.
- **Steps:**
  1. Press **Manage Tags**.
  2. Type `lent out` in **New tag** and press **Add**.
- **Expected:** a message that tag names cannot contain spaces. The text stays
  in the box, so it can be corrected.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-13.png](screenshots/TC-13.png)

### TC-14 A wrong Kindle address is refused

- **Priority:** Normal
- **Preconditions:** signed in.
- **Steps:**
  1. Press the account name at the bottom of the sidebar, then **Kindle Email…**.
  2. Type `not-an-address` and press **Save**.
- **Expected:** "That is not an e-mail address. A Kindle address looks like
  name_a1b2c3@kindle.com." Nothing is saved.
- **Actual:** as expected. **Pass.**
- **Evidence:** [TC-14.png](screenshots/TC-14.png)

## The Librarian

### TC-15 The Librarian is off in a new installation

- **Priority:** Critical
- **Preconditions:** a new installation; signed in.
- **Steps:**
  1. Press **Librarian** in the sidebar.
- **Expected:** the panel says that the Librarian is off and that an admin can
  turn it on. Nothing is searched.
- **Actual:** "The librarian is off. An admin can turn it on." **Pass.**
- **Evidence:** [TC-15.png](screenshots/TC-15.png)

### TC-16 An admin turns the Librarian on, and the books are indexed

- **Priority:** Critical
- **Preconditions:** signed in as an admin. 3 more books uploaded:
  `sax-rohmer_brood-of-the-witch-queen.epub`, `john-buchan_huntingtower.epub`,
  `e-m-forster_aspects-of-the-novel.epub`.
- **Steps:**
  1. Open **Admin → Librarian**.
  2. Type a key in **API key** and press **Save key**.
  3. Tick **The librarian is on**.
  4. Wait, and watch the **Indexing** counts.
- **Expected:** "A key is set" after step 2; "Turned on." after step 3. The
  counts move until every book is indexed, with no failures.
- **Actual:** "A key is set" and "Turned on." appeared. All 5 books (with the copy from TC-07) were indexed in about 5 minutes, with 0 failures. The page then said "The librarian is ready: every book is indexed." **Pass.**
- **Evidence:** [TC-16a.png](screenshots/TC-16a.png), [TC-16b.png](screenshots/TC-16b.png), [TC-16c.png](screenshots/TC-16c.png)

### TC-17 Ask the Librarian a question the books answer

- **Priority:** Smoke
- **Preconditions:** TC-16 done.
- **Steps:**
  1. Press **Librarian**.
  2. Ask "What does Forster mean by flat and round characters?".
  3. Press the first cited book.
- **Expected:** the reply says how many books were searched and shows
  passages, each with its book and a link. The passages come from *Aspects of
  the Novel*. Step 3 opens that book.
- **Actual:** "Searched 5 of 5 books · bm25+dense", then 3 passages, all from *Aspects of the Novel*, chapter "IV: People". They are the passages where Forster defines flat and round characters. The first citation opened the book's page, with the panel still open. **Pass.**
- **Evidence:** [TC-17a.png](screenshots/TC-17a.png), [TC-17b.png](screenshots/TC-17b.png)

### TC-18 The Send button stays off for an empty question

- **Priority:** Normal
- **Preconditions:** TC-16 done.
- **Steps:**
  1. Press **Librarian**.
  2. Type three spaces in the question box.
- **Expected:** **Send** cannot be pressed.
- **Actual:** **Send** stayed off. **Pass.**
- **Evidence:** [TC-18.png](screenshots/TC-18.png)

### TC-19 Ask the Librarian nonsense

- **Priority:** Normal
- **Preconditions:** TC-16 done.
- **Steps:**
  1. Press **Librarian**.
  2. Ask `qwzx flarb snorkel 7731`.
- **Expected:** the Librarian answers without an error. It shows no passage,
  or makes clear that the passages are only the closest it found.
- **Actual:** No error. But the reply showed 3 passages from *Huntingtower* that have nothing to do with the question, under the line "Here are the passages in your library that match your question." The reader is told that unrelated text matches. **Defect D-3** ([#237](https://github.com/eugene-chekan/libra/issues/237)).
- **Evidence:** [TC-19.png](screenshots/TC-19.png)
- **Retest, 7 December:** the reply is "I couldn't find anything in your
  library about that.", with no passage. **Pass.**
  [TC-19-retest.png](screenshots/TC-19-retest.png). TC-17, the question the
  books answer, still gets its 3 passages:
  [TC-17-retest.png](screenshots/TC-17-retest.png).

## Roles, sessions and layout

### TC-20 A reader who is not an admin cannot reach the admin pages

- **Priority:** Critical
- **Preconditions:** signed in as `admin`.
- **Steps:**
  1. Open **Admin → Users**, press **+ Add User**, make the reader
     `reader-mt` (not an admin).
  2. Sign out, and sign in as `reader-mt`.
  3. Look at the sidebar. Then open `/admin/users` directly.
  4. Ask the server for the user list: `GET /api/users`.
- **Expected:** no **Admin** link in the sidebar. `/admin/users` shows no user
  list. The server answers 403 (forbidden).
- **Actual:** No **Admin** link. `/admin/users` sent the reader back to the Library. `GET /api/users` answered 403. **Pass.**
- **Evidence:** [TC-20.png](screenshots/TC-20.png)

### TC-21 Sign out, then press Back

- **Priority:** Critical
- **Preconditions:** signed in.
- **Steps:**
  1. Open **Shelves**.
  2. Sign out through the account menu.
  3. Press the browser's **Back** button.
- **Expected:** step 2 opens `/login`. Step 3 does not show the shelves: it
  stays on, or goes back to, `/login`.
- **Actual:** `/login` after sign-out, and still `/login` after **Back**. **Pass.**
- **Evidence:** [TC-21.png](screenshots/TC-21.png)

### TC-22 The phone layout

- **Priority:** Normal
- **Preconditions:** a window 390 × 844, the size of a phone.
- **Steps:**
  1. Sign in.
  2. Open the menu.
- **Expected:** the library fills the narrow screen with no sideways
  scrolling. The sidebar is hidden behind a menu button, and opens over the
  page.
- **Actual:** The library fits the width. The menu button opens the sidebar over the page. **Pass.**
- **Evidence:** [TC-22a.png](screenshots/TC-22a.png), [TC-22b.png](screenshots/TC-22b.png)
