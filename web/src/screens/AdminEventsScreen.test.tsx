import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { ApiError } from '../api/errors'
import { EVENTS_PAGE_SIZE, fakeEvent, FakeLibraApi, fakeUser } from '../api/FakeLibraApi'
import type { LibraEvent } from '../api/types'
import { createQueryClient } from '../queryClient'
import { AdminEventsScreen } from './AdminEventsScreen'

function renderScreen(events: LibraEvent[], prepare?: (api: FakeLibraApi) => void) {
  const admin = fakeUser({ is_admin: true })
  const api = new FakeLibraApi({ users: [admin], signedInAs: admin, events })
  prepare?.(api)
  render(
    <ApiProvider api={api}>
      <QueryClientProvider client={createQueryClient()}>
        <AdminEventsScreen />
      </QueryClientProvider>
    </ApiProvider>
  )
}

const rows = async () =>
  within(await screen.findByRole('list', { name: 'Events' })).getAllByRole('listitem')

describe('AdminEventsScreen', () => {
  it('lists what happened, newest first, each with its time', async () => {
    renderScreen([
      fakeEvent({ kind: 'sign_in', actor: 'anna', created_at: '2026-12-20T10:00:00Z' }),
      fakeEvent({ kind: 'book_uploaded', actor: 'eugene', subject: 'Dune' }),
    ])

    const [first, second] = await rows()
    expect(first).toHaveTextContent('eugene added the book “Dune”')
    expect(second).toHaveTextContent('anna signed in')
    expect(second?.querySelector('time')).toHaveAttribute('datetime', '2026-12-20T10:00:00Z')
    expect(screen.queryByRole('button', { name: 'Show older' })).not.toBeInTheDocument()
  })

  it('adds the older ones on request, and then offers no more', async () => {
    renderScreen(Array.from({ length: EVENTS_PAGE_SIZE + 3 }, () => fakeEvent()))
    expect(await rows()).toHaveLength(EVENTS_PAGE_SIZE)

    await userEvent.click(screen.getByRole('button', { name: 'Show older' }))

    await waitFor(async () => expect(await rows()).toHaveLength(EVENTS_PAGE_SIZE + 3))
    expect(screen.queryByRole('button', { name: 'Show older' })).not.toBeInTheDocument()
  })

  it('says so when there is nothing yet', async () => {
    renderScreen([])

    expect(await screen.findByText('Nothing has happened yet')).toBeInTheDocument()
  })

  it('shows why it could not load, with a way to try again', async () => {
    renderScreen([], (api) => {
      api.listEvents = () => Promise.reject(new ApiError(500, 'The server ran into a problem.'))
    })

    expect(await screen.findByText('The server ran into a problem.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /try again|retry/i })).toBeInTheDocument()
  })
})
