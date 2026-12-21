import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import {
  CURRENT_PASSWORD_WRONG,
  fakeBook,
  fakeNote,
  FakeLibraApi,
  fakeUser,
  type FakeUser,
} from '../api/FakeLibraApi'
import { createQueryClient } from '../queryClient'
import { SessionProvider } from '../session/SessionProvider'
import { PASSWORDS_DIFFER, ProfileScreen } from './ProfileScreen'

const SENDER = 'books@mylibra.example'

function renderProfile(
  overrides: Partial<FakeUser> = {},
  extra: Partial<ConstructorParameters<typeof FakeLibraApi>[0]> = {}
) {
  const reader = fakeUser({ username: 'eugene', ...overrides })
  const api = new FakeLibraApi({
    users: [reader],
    signedInAs: reader,
    kindleSender: SENDER,
    ...extra,
  })
  render(
    <QueryClientProvider client={createQueryClient()}>
      <ApiProvider api={api}>
        <SessionProvider>
          <MemoryRouter>
            <ProfileScreen />
          </MemoryRouter>
        </SessionProvider>
      </ApiProvider>
    </QueryClientProvider>
  )
  return { api, reader }
}

/** The part of the page under one heading. */
async function section(name: string) {
  const heading = await screen.findByRole('heading', { name, level: 2 })
  return within(heading.closest('section')!)
}

describe('ProfileScreen', () => {
  it('shows who is signed in, their role, and since when', async () => {
    renderProfile({ is_admin: false, created_at: '2026-08-22T10:00:00Z' })

    const account = await section('Account')
    expect(account.getByText('eugene')).toBeInTheDocument()
    expect(account.getByText('Reader')).toBeInTheDocument()
    expect(account.getByText(/2026/)).toBeInTheDocument()
  })

  it('says so when the reader is an admin', async () => {
    renderProfile({ is_admin: true })

    expect((await section('Account')).getByText('Admin')).toBeInTheDocument()
  })

  it('counts finished books, books in progress and notes', async () => {
    const reader = fakeUser({ username: 'eugene' })
    renderProfile(reader, {
      books: [
        fakeBook({ id: 1, progress: 1 }),
        fakeBook({ id: 2, progress: 1 }),
        fakeBook({ id: 3, progress: 0.4 }),
        fakeBook({ id: 4, progress: 0 }),
      ],
      notes: [
        fakeNote({ user_id: reader.id, book_id: 1 }),
        fakeNote({ user_id: reader.id, book_id: 3 }),
        fakeNote({ user_id: reader.id, book_id: 3 }),
        fakeNote({ user_id: reader.id + 1, book_id: 3 }),
      ],
    })

    const reading = await section('Reading')
    const value = async (label: string) => (await reading.findByText(label)).nextElementSibling
    expect(await value('Finished')).toHaveTextContent('2')
    expect(await value('Reading now')).toHaveTextContent('1')
    expect(await value('Notes')).toHaveTextContent('3')
  })
})

describe('ProfileScreen, Kindle email', () => {
  it('shows the saved address and the sender to approve', async () => {
    renderProfile({ kindle_email: 'old@kindle.com' })

    const kindle = await section('Kindle email')
    expect(kindle.getByLabelText('Send-to-Kindle address')).toHaveValue('old@kindle.com')
    expect(await kindle.findByText(SENDER)).toBeInTheDocument()
  })

  it('saves a new address and says so', async () => {
    const { reader } = renderProfile({ kindle_email: null })
    const kindle = await section('Kindle email')

    await userEvent.type(kindle.getByLabelText('Send-to-Kindle address'), ' new@kindle.com ')
    await userEvent.click(kindle.getByRole('button', { name: 'Save' }))

    expect(await kindle.findByRole('status')).toHaveTextContent('Saved.')
    expect(reader.kindle_email).toBe('new@kindle.com')
  })

  it('removes the address when the box is emptied', async () => {
    const { reader } = renderProfile({ kindle_email: 'old@kindle.com' })
    const kindle = await section('Kindle email')

    await userEvent.clear(kindle.getByLabelText('Send-to-Kindle address'))
    await userEvent.click(kindle.getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(reader.kindle_email).toBeNull())
  })

  it('refuses text that is not an address, and asks the server nothing', async () => {
    const { api, reader } = renderProfile()
    const kindle = await section('Kindle email')

    await userEvent.type(kindle.getByLabelText('Send-to-Kindle address'), 'nope')
    await userEvent.click(kindle.getByRole('button', { name: 'Save' }))

    expect(await kindle.findByRole('status')).toHaveTextContent('That is not an e-mail address.')
    expect(api.calls).not.toContain(`updateUser:${reader.id}`)
  })
})

describe('ProfileScreen, password', () => {
  async function fill(current: string, next: string, again: string) {
    const password = await section('Password')
    await userEvent.type(password.getByLabelText('Current password'), current)
    await userEvent.type(password.getByLabelText('New password'), next)
    await userEvent.type(password.getByLabelText('New password again'), again)
    await userEvent.click(password.getByRole('button', { name: 'Change password' }))
    return password
  }

  it('changes it, says the other devices are signed out, and empties the boxes', async () => {
    const { reader } = renderProfile({ password: 'old-one' })

    const password = await fill('old-one', 'new-one', 'new-one')

    expect(await password.findByRole('status')).toHaveTextContent(
      'Password changed. Your other devices are signed out.'
    )
    expect(reader.password).toBe('new-one')
    for (const label of ['Current password', 'New password', 'New password again']) {
      expect(password.getByLabelText(label)).toHaveValue('')
    }
  })

  it('keeps the old one when the current password is wrong', async () => {
    const { reader } = renderProfile({ password: 'old-one' })

    const password = await fill('a-guess', 'new-one', 'new-one')

    expect(await password.findByRole('status')).toHaveTextContent(CURRENT_PASSWORD_WRONG)
    expect(reader.password).toBe('old-one')
    expect(password.getByLabelText('New password')).toHaveValue('new-one')
  })

  it('stops when the two new passwords differ, and asks the server nothing', async () => {
    const { api, reader } = renderProfile({ password: 'old-one' })

    const password = await fill('old-one', 'new-one', 'new-0ne')

    expect(await password.findByRole('status')).toHaveTextContent(PASSWORDS_DIFFER)
    expect(api.calls).not.toContain(`updateUser:${reader.id}`)
  })

  it('cannot be sent until all three boxes are filled', async () => {
    renderProfile()
    const password = await section('Password')

    expect(password.getByRole('button', { name: 'Change password' })).toBeDisabled()
  })

  it('tells a password manager which box is which', async () => {
    renderProfile()
    const password = await section('Password')

    expect(password.getByLabelText('Current password')).toHaveAttribute(
      'autocomplete',
      'current-password'
    )
    expect(password.getByLabelText('New password')).toHaveAttribute('autocomplete', 'new-password')
  })
})
