import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { fakeUser, FakeLibraApi } from '../api/FakeLibraApi'
import { SessionProvider } from '../session/SessionProvider'
import { HelpScreen } from './HelpScreen'

function renderAs(isAdmin: boolean) {
  const user = fakeUser({ username: 'eugene', is_admin: isAdmin })
  return render(
    <ApiProvider api={new FakeLibraApi({ users: [user], signedInAs: user })}>
      <SessionProvider>
        <MemoryRouter>
          <HelpScreen />
        </MemoryRouter>
      </SessionProvider>
    </ApiProvider>
  )
}

describe('HelpScreen', () => {
  it('shows the user guide, with its title as the page heading', async () => {
    renderAs(false)

    expect(
      await screen.findByRole('heading', { name: 'libra user guide', level: 1 })
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Send to Kindle', level: 2 })).toBeInTheDocument()
    expect(screen.getAllByRole('list').length).toBeGreaterThan(0)
  })

  it('leaves the admin part out for a reader', async () => {
    renderAs(false)

    await screen.findByRole('heading', { name: 'libra user guide', level: 1 })
    expect(screen.queryByRole('heading', { name: 'For admins' })).not.toBeInTheDocument()
  })

  it('shows the admin part to an admin', async () => {
    renderAs(true)

    expect(await screen.findByRole('heading', { name: 'For admins', level: 2 })).toBeInTheDocument()
  })
})
