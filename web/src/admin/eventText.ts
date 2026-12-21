import type { EventKind, LibraEvent } from '../api/types'

const someone = (event: LibraEvent) => event.actor ?? 'Somebody'
const own = (event: LibraEvent) => event.actor === event.subject

const TEXT: Record<EventKind, (event: LibraEvent) => string> = {
  sign_in: (e) => `${someone(e)} signed in`,
  sign_in_failed: (e) =>
    e.subject ? `Failed sign-in as ${e.subject}` : 'Failed sign-in with an unknown username',
  sign_out: (e) => `${someone(e)} signed out`,
  book_uploaded: (e) => `${someone(e)} added the book “${e.subject}”`,
  book_updated: (e) => `${someone(e)} edited the book “${e.subject}”`,
  book_deleted: (e) => `${someone(e)} deleted the book “${e.subject}”`,
  book_sent_to_kindle: (e) => `${someone(e)} sent a book to their Kindle`,
  user_created: (e) => `${someone(e)} created the account ${e.subject}`,
  user_updated: (e) =>
    own(e)
      ? `${someone(e)} changed their own account`
      : `${someone(e)} changed the account ${e.subject}`,
  password_changed: (e) =>
    own(e)
      ? `${someone(e)} changed their own password`
      : `${someone(e)} set a new password for ${e.subject}`,
  user_deleted: (e) => `${someone(e)} deleted the account ${e.subject}`,
  settings_changed: (e) => `${someone(e)} changed the settings`,
  test_email_sent: (e) => `${someone(e)} sent a test email`,
  sessions_pruned: (e) => `${someone(e)} cleared the expired sessions`,
  database_vacuumed: (e) => `${someone(e)} reclaimed database space`,
  orphan_deleted: (e) => `${someone(e)} deleted the stray file ${e.subject}`,
}

/** One event as a sentence. */
export function eventText(event: LibraEvent): string {
  return TEXT[event.kind](event)
}
