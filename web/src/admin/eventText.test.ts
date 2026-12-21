import { describe, expect, it } from 'vitest'

import { fakeEvent } from '../api/FakeLibraApi'
import { eventText } from './eventText'

describe('eventText', () => {
  it.each([
    [{ kind: 'sign_in' }, 'eugene signed in'],
    [{ kind: 'sign_in_failed', actor: null, subject: 'anna' }, 'Failed sign-in as anna'],
    [{ kind: 'sign_in_failed', actor: null }, 'Failed sign-in with an unknown username'],
    [{ kind: 'book_uploaded', subject: 'Dune' }, 'eugene added the book “Dune”'],
    [{ kind: 'book_sent_to_kindle' }, 'eugene sent a book to their Kindle'],
    [{ kind: 'user_updated', subject: 'anna' }, 'eugene changed the account anna'],
    [{ kind: 'user_updated', subject: 'eugene' }, 'eugene changed their own account'],
    [{ kind: 'password_changed', subject: 'anna' }, 'eugene set a new password for anna'],
    [{ kind: 'password_changed', subject: 'eugene' }, 'eugene changed their own password'],
  ] as const)('%o reads as "%s"', (event, text) => {
    expect(eventText(fakeEvent(event))).toBe(text)
  })
})
