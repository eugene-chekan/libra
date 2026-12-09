import { QueryClientProvider } from '@tanstack/react-query'
import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useEffect } from 'react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import {
  fakeBook,
  fakeUser,
  FakeLibraApi,
  type FakeLibrarian,
  type FakeSettings,
} from '../api/FakeLibraApi'
import type { Conversation } from '../api/types'
import { createQueryClient } from '../queryClient'
import { routes } from '../routes'
import { FakeLibrarianService } from './FakeLibrarianService'
import { LibrarianPanel } from './LibrarianPanel'
import { LibrarianProvider, useLibrarian } from './LibrarianProvider'
import type { LibrarianService } from './LibrarianService'
import { LibrarianServiceProvider } from './LibrarianServiceContext'

afterEach(() => localStorage.clear())

/** Opens the panel on mount and renders a marker for whatever route is active — the
 *  stand-in for "the page underneath" a citation click should land on. */
function AutoOpen() {
  const { open } = useLibrarian()
  useEffect(() => {
    open()
    // Runs once, on mount: `open` is a fresh function identity every render of
    // `LibrarianProvider`, and depending on it would re-open on every re-render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  return null
}

/** `getConversation()` always rejects — exercises the panel's own load-error rendering,
 *  not just the provider's state (`LibrarianProvider.test.tsx` already covers that). */
class FailingConversationService extends FakeLibrarianService {
  async getConversation(): Promise<Conversation> {
    throw new Error('Could not reach the server.')
  }
}

function renderPanel({
  books = [{ id: 1, title: 'Dune' }],
  service,
  settings,
  librarian,
}: {
  books?: { id: number; title: string }[]
  service?: LibrarianService
  settings?: Partial<FakeSettings>
  librarian?: Partial<FakeLibrarian>
} = {}) {
  const user = fakeUser()
  const api = new FakeLibraApi({
    users: [user],
    signedInAs: user,
    books: books.map((book) => fakeBook(book)),
    settings,
    librarian,
  })
  render(
    <MemoryRouter initialEntries={['/library']}>
      <ApiProvider api={api}>
        <QueryClientProvider client={createQueryClient()}>
          <LibrarianServiceProvider service={service ?? new FakeLibrarianService({ books })}>
            <LibrarianProvider>
              <AutoOpen />
              <LibrarianPanel />
              <Routes>
                <Route path="/library" element={<div>Library page</div>} />
                <Route path="/books/:id" element={<div>Book page</div>} />
                <Route path={routes.reader} element={<div>Reader</div>} />
              </Routes>
            </LibrarianProvider>
          </LibrarianServiceProvider>
        </QueryClientProvider>
      </ApiProvider>
    </MemoryRouter>
  )
}

describe('LibrarianPanel', () => {
  it('shows the header, and a line saying why the librarian is not ready', async () => {
    renderPanel()

    expect(screen.getByRole('heading', { name: 'Librarian' })).toBeInTheDocument()
    expect(
      await screen.findByText('The librarian is off. An admin can turn it on.')
    ).toBeInTheDocument()
  })

  it('counts the books ready while the library is being indexed', async () => {
    renderPanel({
      books: [
        { id: 1, title: 'Dune' },
        { id: 2, title: 'Emma' },
      ],
      settings: { librarian_enabled: true, llm_api_key: 'sk-test' },
      librarian: { state: 'indexing', indexed: 1 },
    })

    expect(
      await screen.findByText(
        'Indexing your library: 1 of 2 books ready. Answers come from those for now.'
      )
    ).toBeInTheDocument()
  })

  it('shows no state line once every book is indexed', async () => {
    renderPanel({ settings: { librarian_enabled: true, llm_api_key: 'sk-test' } })
    await act(async () => {})

    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  /*
   The panel's only visible way out. Clicking outside and Escape work too, but on a phone the
   panel covers the whole screen — there is nothing outside to click — and there is no Escape
   key, so without this button the librarian is a room with no door.
  */
  it('closes from the button in its header', async () => {
    const user = userEvent.setup()
    renderPanel()
    expect(await screen.findByRole('heading', { name: 'Librarian' })).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Close' }))

    await waitFor(() =>
      expect(screen.queryByRole('heading', { name: 'Librarian' })).not.toBeInTheDocument()
    )
    await act(async () => {})
  })

  it('shows suggestion rows with a real book title substituted in', async () => {
    renderPanel({ books: [{ id: 1, title: 'Dune' }] })
    // The book-templated suggestions come from `useBooks()`, an async fetch — give it
    // a tick to resolve before asserting on its result.
    await act(async () => {})
    expect(screen.getByRole('button', { name: 'What should I read next?' })).toBeInTheDocument()
    expect(
      screen.getByRole('button', { name: 'What are the main themes in Dune?' })
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Find me something like Dune.' })).toBeInTheDocument()
  })

  it('hides the two book-templated suggestions when the library is empty', async () => {
    renderPanel({ books: [] })
    await act(async () => {})
    expect(screen.getByRole('button', { name: 'What should I read next?' })).toBeInTheDocument()
    expect(screen.queryByText(/main themes/)).not.toBeInTheDocument()
  })

  it('shows a load-error card instead of the empty state, when the conversation fails to load', async () => {
    renderPanel({ service: new FailingConversationService({ books: [] }) })

    expect(
      await screen.findByText("Couldn't load your conversation with the librarian.")
    ).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
    expect(
      screen.queryByRole('button', { name: 'What should I read next?' })
    ).not.toBeInTheDocument()
  })

  it('clicking a suggestion sends it and renders the streamed reply', async () => {
    const user = userEvent.setup()
    renderPanel({ books: [{ id: 1, title: 'Dune' }] })

    await user.click(screen.getByRole('button', { name: 'What should I read next?' }))

    expect(await screen.findByText('What should I read next?')).toBeInTheDocument()
    await waitFor(() =>
      expect(screen.getByText(/Dune looks like a good next read/)).toBeInTheDocument()
    )
  })

  it('shows the tool-call status while searching, then a plain line with nothing to expand', async () => {
    // The design expands it to the matched titles. The stub sends none, so a button here
    // would open nothing.
    const user = userEvent.setup()
    renderPanel({ books: [{ id: 1, title: 'Dune' }] })

    await user.click(screen.getByRole('button', { name: 'What should I read next?' }))

    await waitFor(() => expect(screen.getByText(/Searched your library/)).toBeInTheDocument())
    expect(screen.queryByRole('button', { name: /Searched your library/ })).not.toBeInTheDocument()
  })

  it('renders a citation chip that navigates to the book, keeping the panel open', async () => {
    const user = userEvent.setup()
    renderPanel({ books: [{ id: 1, title: 'Dune' }] })

    await user.click(screen.getByRole('button', { name: 'What should I read next?' }))
    await waitFor(() =>
      expect(screen.getByRole('link', { name: /^Cited book/ })).toBeInTheDocument()
    )

    await user.click(screen.getByRole('link', { name: /^Cited book/ }))

    expect(await screen.findByText('Book page')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Librarian' })).toBeInTheDocument()
  })

  it('opens the reader from a chapter link, and closes the panel over it', async () => {
    const user = userEvent.setup()
    renderPanel({ books: [{ id: 1, title: 'Dune' }] })

    await user.click(screen.getByRole('button', { name: 'What should I read next?' }))
    await user.click(await screen.findByRole('link', { name: 'Open in the reader' }))

    expect(await screen.findByText('Reader')).toBeInTheDocument()
    await waitFor(() =>
      expect(screen.queryByRole('heading', { name: 'Librarian' })).not.toBeInTheDocument()
    )
  })

  it('shows the unavailable error card, with a Try again button', async () => {
    const user = userEvent.setup()
    renderPanel({ books: [] })

    await user.click(screen.getByRole('button', { name: 'What should I read next?' }))
    // Second message triggers the fake's unavailable path.
    const composer = screen.getByPlaceholderText('Ask about your library…')
    await user.type(composer, 'make the librarian unavailable')
    await user.click(screen.getByRole('button', { name: 'Send' }))

    expect(await screen.findByText('The librarian is unavailable right now.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })

  it('"Try again" resends the text that failed, even though the composer was already cleared', async () => {
    const user = userEvent.setup()
    const service = new FakeLibrarianService({ books: [] })
    const sendMessage = vi.spyOn(service, 'sendMessage')
    renderPanel({ books: [], service })

    const composer = screen.getByPlaceholderText('Ask about your library…')
    await user.type(composer, 'make the librarian unavailable')
    await user.click(screen.getByRole('button', { name: 'Send' }))

    expect(await screen.findByText('The librarian is unavailable right now.')).toBeInTheDocument()
    // The composer clears on send, same as any other message — the failed text has to
    // survive somewhere else for "Try again" to have anything to resend.
    expect(composer).toHaveValue('')
    expect(sendMessage).toHaveBeenCalledTimes(1)

    await user.click(screen.getByRole('button', { name: 'Try again' }))

    await waitFor(() => expect(sendMessage).toHaveBeenCalledTimes(2))
    expect(sendMessage).toHaveBeenLastCalledWith(
      expect.anything(),
      'make the librarian unavailable',
      'bm25+dense'
    )
  })

  it("disables the send button while empty, and enables it once there's text", async () => {
    const user = userEvent.setup()
    renderPanel()

    const send = screen.getByRole('button', { name: 'Send' })
    expect(send).toBeDisabled()

    await user.type(screen.getByPlaceholderText('Ask about your library…'), 'hello')
    expect(send).toBeEnabled()
  })

  it('Enter sends; Shift+Enter inserts a newline', async () => {
    const user = userEvent.setup()
    renderPanel({ books: [{ id: 1, title: 'Dune' }] })

    const composer = screen.getByPlaceholderText('Ask about your library…')
    await user.type(composer, 'next?')
    await user.keyboard('{Shift>}{Enter}{/Shift}')
    expect(composer).toHaveValue('next?\n')

    await user.type(composer, '{Enter}')
    expect(await screen.findByText(/looks like a good next read/)).toBeInTheDocument()
  })

  it('closes on Escape', async () => {
    const user = userEvent.setup()
    renderPanel()
    expect(screen.getByRole('heading', { name: 'Librarian' })).toBeInTheDocument()

    await user.keyboard('{Escape}')

    await waitFor(() =>
      expect(screen.queryByRole('heading', { name: 'Librarian' })).not.toBeInTheDocument()
    )
  })

  it('closes on an overlay click', async () => {
    const user = userEvent.setup()
    renderPanel()
    expect(screen.getByRole('heading', { name: 'Librarian' })).toBeInTheDocument()

    // The overlay sits behind Dialog.Content, dimming the page underneath — it has no
    // accessible role (it's aria-hidden, being decorative), so it's targeted by its
    // CSS-module class rather than by role or text.
    const overlay = document.querySelector<HTMLElement>('[class*="overlay"]')
    expect(overlay).not.toBeNull()
    await user.click(overlay as HTMLElement)

    await waitFor(() =>
      expect(screen.queryByRole('heading', { name: 'Librarian' })).not.toBeInTheDocument()
    )
  })
})

describe('LibrarianPanel search method and new chat', () => {
  const WITH_KEY = { librarian_enabled: true, llm_api_key: 'sk-test' }

  async function methodOptions(): Promise<string[]> {
    const picker = await screen.findByRole('combobox', { name: 'Search' })
    return Array.from(picker.querySelectorAll('option')).map((option) => option.value)
  }

  it('offers dense+descriptors only while an LLM key is stored', async () => {
    renderPanel()
    expect(await methodOptions()).toEqual(['bm25+dense', 'bm25', 'dense'])
  })

  it('offers dense+descriptors once an LLM key is stored', async () => {
    renderPanel({ settings: WITH_KEY })
    expect(await methodOptions()).toContain('dense+descriptors')
  })

  it('starts at the admin’s method, sends the picked one, and remembers it', async () => {
    const user = userEvent.setup()
    const service = new FakeLibrarianService({ books: [{ id: 1, title: 'Dune' }] })
    const sendMessage = vi.spyOn(service, 'sendMessage')
    renderPanel({ service, settings: { ...WITH_KEY, librarian_method: 'bm25' } })

    const picker = await screen.findByRole('combobox', { name: 'Search' })
    expect(picker).toHaveValue('bm25')
    await user.selectOptions(picker, 'dense+descriptors')
    await user.type(screen.getByPlaceholderText('Ask about your library…'), 'next?{Enter}')

    await waitFor(() =>
      expect(sendMessage).toHaveBeenLastCalledWith(expect.anything(), 'next?', 'dense+descriptors')
    )
    expect(localStorage.getItem('libra.librarian.method')).toBe('dense+descriptors')
  })

  it('goes back to the admin’s method when the remembered one is no longer offered', async () => {
    const user = userEvent.setup()
    const service = new FakeLibrarianService({ books: [{ id: 1, title: 'Dune' }] })
    const sendMessage = vi.spyOn(service, 'sendMessage')
    localStorage.setItem('libra.librarian.method', 'dense+descriptors')
    renderPanel({ service, settings: { librarian_method: 'bm25' } })

    expect(await screen.findByRole('combobox', { name: 'Search' })).toHaveValue('bm25')
    await user.type(screen.getByPlaceholderText('Ask about your library…'), 'next?{Enter}')
    await waitFor(() => expect(sendMessage).toHaveBeenLastCalledWith(1, 'next?', 'bm25'))
  })

  it('New chat empties the panel, and the next question goes to the new conversation', async () => {
    const user = userEvent.setup()
    const service = new FakeLibrarianService({ books: [{ id: 1, title: 'Dune' }] })
    const sendMessage = vi.spyOn(service, 'sendMessage')
    renderPanel({ service })
    const newChat = await screen.findByRole('button', { name: 'New chat' })
    expect(newChat).toBeDisabled()

    const composer = screen.getByPlaceholderText('Ask about your library…')
    await user.type(composer, 'What should I read next?{Enter}')
    expect(await screen.findByText(/looks like a good next read/)).toBeInTheDocument()
    await user.click(newChat)

    expect(await screen.findByText('Ask about your library')).toBeInTheDocument()
    expect(screen.queryByText(/looks like a good next read/)).not.toBeInTheDocument()
    expect(newChat).toBeDisabled()
    await user.type(composer, 'next?{Enter}')
    await waitFor(() => expect(sendMessage).toHaveBeenLastCalledWith(2, 'next?', 'bm25+dense'))
  })
})
