import { QueryClientProvider } from '@tanstack/react-query'
import { act, renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { fakeBook, fakeUser, FakeLibraApi, type FakeBook } from '../api/FakeLibraApi'
import { createQueryClient } from '../queryClient'
import type { OpenBook } from './BookReader'
import { BookReaderProvider } from './BookReaderContext'
import { FakeBookReader } from './FakeBookReader'
import { useReadingPlace, WRITE_AFTER_MS } from './useReadingPlace'

const OPEN: OpenBook = { title: 'The Locked Door', chapters: [] }

function setUp(saved: Partial<FakeBook> = {}, chapter: number | null = null) {
  const user = fakeUser({ id: 1 })
  const api = new FakeLibraApi({
    users: [user],
    signedInAs: user,
    books: [fakeBook({ id: 1, ...saved })],
  })
  const reader = new FakeBookReader()
  const wrapper = ({ children }: { children: ReactNode }) => (
    <ApiProvider api={api}>
      <QueryClientProvider client={createQueryClient()}>
        <BookReaderProvider reader={reader}>{children}</BookReaderProvider>
      </QueryClientProvider>
    </ApiProvider>
  )
  const hook = renderHook(({ open }) => useReadingPlace(1, open, chapter), {
    wrapper,
    initialProps: { open: null as OpenBook | null },
  })
  const book = () => {
    const stored = api.books[0]
    if (!stored) throw new Error('the fixture has no book')
    return stored
  }
  return { api, reader, hook, book }
}

/** Opens the book once its saved place has loaded, the way the screen does. */
async function openBook({ api, hook }: ReturnType<typeof setUp>) {
  await waitFor(() => expect(api.calls).toContain('getBook:1'))
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
  hook.rerender({ open: OPEN })
}

/** Longer than the write delay, so a write would have happened by now. */
async function settle() {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, WRITE_AFTER_MS + 300))
  })
}

describe('useReadingPlace', () => {
  it('goes back to the saved address when the book opens, and writes nothing', async () => {
    const setup = setUp({ position: 'page:4', progress: 0.4 })

    await openBook(setup)

    await waitFor(() => expect(setup.hook.result.current.position.mark).toBe('page:4'))
    await settle()
    expect(setup.reader.calls).toContain('goTo:page:4')
    expect(setup.api.calls.filter((call) => call.startsWith('setBookState'))).toHaveLength(0)
  })

  it('falls back to the percentage for a book saved before addresses were kept', async () => {
    const setup = setUp({ position: null, progress: 0.5 })

    await openBook(setup)

    await waitFor(() => expect(setup.reader.calls).toContain('goToProgress:0.50'))
  })

  it('goes nowhere for a book never opened', async () => {
    const setup = setUp()

    await openBook(setup)
    await settle()

    expect(setup.reader.calls).toEqual([])
  })

  it('resumes once for each open, not again when the saved place changes', async () => {
    const setup = setUp({ position: 'page:4' })
    await openBook(setup)
    await waitFor(() => expect(setup.reader.calls).toEqual(['goTo:page:4']))

    act(() => setup.hook.result.current.next())
    await settle()
    setup.hook.rerender({ open: OPEN })

    expect(setup.reader.calls.filter((call) => call.startsWith('goTo:'))).toHaveLength(1)

    // A new open, as after Try again, is a new chance to resume.
    setup.hook.rerender({ open: { ...OPEN } })
    await waitFor(() =>
      expect(setup.reader.calls.filter((call) => call.startsWith('goTo:'))).toHaveLength(2)
    )
  })

  it('saves a turned page a second later, not at once', async () => {
    const setup = setUp()
    await openBook(setup)

    act(() => setup.hook.result.current.next())
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, WRITE_AFTER_MS / 2))
    })
    expect(setup.book().position).toBeNull()

    await settle()
    expect(setup.book().position).toBe('page:1')
  })

  it('saves the last page as the whole book read', async () => {
    const setup = setUp({ position: 'page:8' })
    await openBook(setup)
    await waitFor(() => expect(setup.hook.result.current.position.mark).toBe('page:8'))

    act(() => setup.hook.result.current.next())
    await settle()

    expect(setup.book().progress).toBe(1)
  })

  it('saves nothing while a link has taken the reader away, and saves on the way back', async () => {
    const setup = setUp({ position: 'page:2' })
    await openBook(setup)
    await waitFor(() => expect(setup.hook.result.current.position.mark).toBe('page:2'))

    act(() => setup.reader.followLink(9))
    await waitFor(() => expect(setup.hook.result.current.returnTo?.mark).toBe('page:2'))
    act(() => setup.hook.result.current.previous())
    await settle()
    expect(setup.book().position).toBe('page:2')

    act(() => setup.hook.result.current.goBack())
    await settle()

    expect(setup.hook.result.current.returnTo).toBeNull()
    expect(setup.reader.calls).toContain('goTo:page:2')
    expect(setup.book().position).toBe('page:2')
  })

  it('keeps the page a link reached when the reader chooses to stay', async () => {
    const setup = setUp({ position: 'page:2' })
    await openBook(setup)
    await waitFor(() => expect(setup.hook.result.current.position.mark).toBe('page:2'))

    act(() => setup.reader.followLink(9))
    await waitFor(() => expect(setup.hook.result.current.returnTo).not.toBeNull())
    act(() => setup.hook.result.current.stayHere())
    await settle()

    expect(setup.hook.result.current.returnTo).toBeNull()
    expect(setup.book().position).toBe('page:9')
  })

  it('writes a waiting save for the page a link leaves, at once', async () => {
    const setup = setUp()
    await openBook(setup)
    act(() => setup.hook.result.current.next())
    await waitFor(() => expect(setup.hook.result.current.position.mark).toBe('page:1'))

    act(() => setup.reader.followLink(9))

    await waitFor(() => expect(setup.book().position).toBe('page:1'))
  })

  it('opens at a chapter, keeping the saved place as the way back and unwritten', async () => {
    const setup = setUp({ position: 'page:2', progress: 0.2 }, 7)

    await openBook(setup)
    await waitFor(() => expect(setup.hook.result.current.position.mark).toBe('page:7'))
    act(() => setup.hook.result.current.next())
    await settle()

    expect(setup.reader.calls).not.toContain('goTo:page:2')
    expect(setup.hook.result.current.returnTo?.mark).toBe('page:2')
    expect(setup.book().position).toBe('page:2')

    act(() => setup.hook.result.current.goBack())
    await waitFor(() => expect(setup.hook.result.current.position.mark).toBe('page:2'))
    expect(setup.hook.result.current.returnTo).toBeNull()
  })

  it('opens a book never read at a chapter with no way back, and saves the reading', async () => {
    const setup = setUp({}, 7)

    await openBook(setup)
    await waitFor(() => expect(setup.hook.result.current.position.mark).toBe('page:7'))
    act(() => setup.hook.result.current.next())
    await settle()

    expect(setup.hook.result.current.returnTo).toBeNull()
    expect(setup.book().position).toBe('page:8')
  })

  it('choosing a chapter closes the way back and saves the chapter', async () => {
    const setup = setUp({ position: 'page:2' })
    await openBook(setup)
    act(() => setup.reader.followLink(9))
    await waitFor(() => expect(setup.hook.result.current.returnTo).not.toBeNull())

    act(() => setup.hook.result.current.goToChapter(5))
    await settle()

    expect(setup.hook.result.current.returnTo).toBeNull()
    expect(setup.book().position).toBe('page:5')
  })
})
