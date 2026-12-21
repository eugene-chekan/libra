import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { fakeUser, FakeLibraApi } from '../api/FakeLibraApi'
import { SessionProvider } from '../session/SessionProvider'
import { HelpScreen } from './HelpScreen'

function renderAs(isAdmin: boolean, address = '/help') {
  const user = fakeUser({ username: 'eugene', is_admin: isAdmin })
  return render(
    <ApiProvider api={new FakeLibraApi({ users: [user], signedInAs: user })}>
      <SessionProvider>
        <MemoryRouter initialEntries={[address]}>
          <HelpScreen />
        </MemoryRouter>
      </SessionProvider>
    </ApiProvider>
  )
}

const contents = () => screen.findByRole('navigation', { name: 'On this page' })

/** The contents with their list open: it starts closed on a narrow page, which jsdom counts as. */
async function openContents() {
  const nav = within(await contents())
  await userEvent.click(nav.getByRole('button', { name: 'On this page' }))
  return nav
}

afterEach(() => {
  Reflect.deleteProperty(Element.prototype, 'scrollIntoView')
})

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

  it('links every section in the contents to its heading', async () => {
    renderAs(true)

    const links = (await openContents()).getAllByRole('link')
    const headings = [
      ...screen.getAllByRole('heading', { level: 2 }),
      ...screen.getAllByRole('heading', { level: 3 }),
    ]

    expect(links).toHaveLength(headings.length)
    for (const link of links) {
      const target = document.getElementById(link.getAttribute('href')!.slice(1))
      expect(target).toHaveTextContent(link.textContent)
    }
  })

  it('leaves the admin sections out of the contents for a reader', async () => {
    renderAs(false)

    const nav = await openContents()
    expect(nav.getByRole('link', { name: 'Send to Kindle' })).toBeInTheDocument()
    expect(nav.queryByRole('link', { name: 'For admins' })).not.toBeInTheDocument()
    expect(nav.queryByRole('link', { name: 'Maintenance' })).not.toBeInTheDocument()
  })

  it('closes the opened contents once a section is chosen', async () => {
    renderAs(false)
    const nav = within(await contents())
    const toggle = nav.getByRole('button', { name: 'On this page' })
    expect(toggle).toHaveAttribute('aria-expanded', 'false')

    await userEvent.click(toggle)
    expect(toggle).toHaveAttribute('aria-expanded', 'true')

    await userEvent.click(nav.getByRole('link', { name: 'Reading' }))
    expect(toggle).toHaveAttribute('aria-expanded', 'false')
  })

  it('goes to the section named in the address when the page opens', async () => {
    const scrolledTo: string[] = []
    Element.prototype.scrollIntoView = vi.fn(function (this: Element) {
      scrolledTo.push(this.id)
    })

    renderAs(false, '/help#send-to-kindle')

    await contents()
    expect(scrolledTo).toEqual(['send-to-kindle'])
  })
})
