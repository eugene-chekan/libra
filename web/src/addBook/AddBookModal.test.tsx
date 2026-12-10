import { QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { ApiError, messageFor } from '../api/errors'
import { fakeShelf, fakeTag, fakeUser, FakeLibraApi } from '../api/FakeLibraApi'
import { createQueryClient } from '../queryClient'
import { bookPath } from '../routes'
import { SessionProvider } from '../session/SessionProvider'
import { AddBookModal } from './AddBookModal'

function renderModal({
  admin = false,
  strict = false,
  ...apiOptions
}: { admin?: boolean; strict?: boolean } & ConstructorParameters<typeof FakeLibraApi>[0] = {}) {
  const user = fakeUser({ id: 1, username: 'reader1', is_admin: admin })
  const api = new FakeLibraApi({ users: [user], signedInAs: user, ...apiOptions })
  const onClose = vi.fn()
  const view = render(
    <MemoryRouter initialEntries={['/library']}>
      <ApiProvider api={api}>
        <QueryClientProvider client={createQueryClient()}>
          <SessionProvider>
            <AddBookModal onClose={onClose} />
          </SessionProvider>
        </QueryClientProvider>
      </ApiProvider>
    </MemoryRouter>,
    { reactStrictMode: strict }
  )
  return { api, onClose, unmount: view.unmount }
}

function epubFile(name = 'dune.epub') {
  return new File(['epub bytes'], name, { type: 'application/epub+zip' })
}

describe('AddBookModal, drop step', () => {
  it('offers a file picker that only takes an EPUB', () => {
    renderModal()

    const input = screen.getByLabelText(/drag an epub here/i)
    expect(input).toHaveAttribute('type', 'file')
    expect(input).toHaveAttribute('accept', '.epub')
  })

  it('shows the drag-over prompt only while a file is over the zone', () => {
    renderModal()
    const input = screen.getByLabelText(/drag an epub here/i)

    fireEvent.dragOver(input)
    expect(screen.getByText('Drop it here')).toBeInTheDocument()

    fireEvent.dragLeave(input)
    expect(screen.queryByText('Drop it here')).not.toBeInTheDocument()
  })

  it('closes without uploading anything on Cancel', async () => {
    const user = userEvent.setup()
    const { api, onClose } = renderModal()

    await user.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(onClose).toHaveBeenCalled()
    expect(api.calls).not.toContain('uploadBook')
  })

  it('shows a busy state while the upload is in flight', async () => {
    const user = userEvent.setup()
    const { api } = renderModal()
    let resolveUpload: (value: Awaited<ReturnType<typeof api.uploadBook>>) => void = () => {}
    vi.spyOn(api, 'uploadBook').mockReturnValue(
      new Promise((resolve) => {
        resolveUpload = resolve
      })
    )

    await user.upload(screen.getByLabelText(/drag an epub here/i), epubFile())

    expect(await screen.findByText('Uploading…')).toBeInTheDocument()
    resolveUpload({
      id: 9,
      title: 'Dune',
      author: 'Frank Herbert',
      format: 'epub',
      year: null,
      blurb: null,
      pages: null,
      has_cover: false,
      cover_version: null,
      tag_ids: [],
      shelf_id: null,
      rating: 0,
      progress: 0,
      position: null,
      last_sent_at: null,
    })
    await screen.findByLabelText('Title')
  })

  it('shows the server refusal and leaves the drop zone in place', async () => {
    // Dropped, not picked: `accept=".epub"` only filters the native file
    // dialog, so a non-EPUB can still arrive by drag-and-drop, and that path
    // is what actually exercises the server's refusal rather than the
    // browser's own filtering.
    renderModal()
    const input = screen.getByLabelText(/drag an epub here/i)

    fireEvent.drop(input, { dataTransfer: { files: [new File(['x'], 'notes.pdf')] } })

    expect(
      await screen.findByText('Only .epub files are supported in this phase')
    ).toBeInTheDocument()
    expect(screen.getByLabelText(/drag an epub here/i)).toBeInTheDocument()
  })

  it('says a file is already in the library, and links to that book', async () => {
    const user = userEvent.setup()
    const { api, onClose } = renderModal()
    const existing = await api.uploadBook(epubFile())

    await user.upload(screen.getByLabelText(/drag an epub here/i), epubFile('copy.epub'))

    expect(
      await screen.findByText(`"${existing.title}" is already in the library`)
    ).toBeInTheDocument()
    const link = screen.getByRole('link', { name: 'Open the book' })
    expect(link).toHaveAttribute('href', bookPath(existing.id))
    await user.click(link)
    expect(onClose).toHaveBeenCalled()
  })

  it('shows the configured failure for an oversized or malformed upload', async () => {
    const user = userEvent.setup()
    renderModal({ uploadFailure: { status: 413, detail: 'That file is too large' } })

    await user.upload(screen.getByLabelText(/drag an epub here/i), epubFile())

    expect(await screen.findByText('That file is too large')).toBeInTheDocument()
  })
})

describe('AddBookModal, confirm step', () => {
  async function uploadAndConfirm(
    options: { admin?: boolean } & ConstructorParameters<typeof FakeLibraApi>[0] = {}
  ) {
    const user = userEvent.setup()
    const result = renderModal(options)
    await user.upload(screen.getByLabelText(/drag an epub here/i), epubFile('dune.epub'))
    await screen.findByLabelText('Title')
    return { user, ...result }
  }

  it('arrives filled in with what the upload parsed', async () => {
    await uploadAndConfirm({
      uploadMetadata: { title: 'Dune', author: 'Frank Herbert', year: 1965 },
    })

    expect(screen.getByLabelText('Title')).toHaveValue('Dune')
    expect(screen.getByLabelText('Author')).toHaveValue('Frank Herbert')
    expect(screen.getByLabelText('Year')).toHaveValue('1965')
  })

  it('saves a field an admin changed when Done is clicked, and then closes', async () => {
    const { user, api, onClose } = await uploadAndConfirm({
      admin: true,
      uploadMetadata: { title: 'The Secret History', year: null },
    })

    await user.type(screen.getByLabelText('Year'), '1839')
    await user.click(screen.getByRole('button', { name: 'Done' }))

    await waitFor(() => expect(api.books[0]?.year).toBe(1839))
    await waitFor(() => expect(onClose).toHaveBeenCalled())
  })

  it('stays open and says why when a changed field fails the check', async () => {
    const { user, api, onClose } = await uploadAndConfirm({ admin: true })

    await user.type(screen.getByLabelText('Year'), '19x5')
    await user.click(screen.getByRole('button', { name: 'Done' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('The year has to be a number.')
    expect(onClose).not.toHaveBeenCalled()
    expect(api.calls.some((call) => call.startsWith('updateBook'))).toBe(false)
  })

  it('stays open and shows the refusal when the server does not save the change', async () => {
    const { user, api, onClose } = await uploadAndConfirm({ admin: true })
    api.books.splice(0)

    await user.type(screen.getByLabelText('Year'), '1839')
    await user.click(screen.getByRole('button', { name: 'Done' }))

    expect(await screen.findByRole('alert')).toBeInTheDocument()
    expect(onClose).not.toHaveBeenCalled()
  })

  it('disables Done while the change is saving, so a second click cannot save twice', async () => {
    const { user, api } = await uploadAndConfirm({ admin: true })
    vi.spyOn(api, 'updateBook').mockReturnValue(new Promise(() => {}))

    await user.type(screen.getByLabelText('Year'), '1839')
    await user.click(screen.getByRole('button', { name: 'Done' }))

    await waitFor(() => expect(screen.getByRole('button', { name: 'Done' })).toBeDisabled())
  })

  it('shows the parsed fields read-only for a reader who is not an admin', async () => {
    await uploadAndConfirm({ admin: false })

    expect(screen.getByLabelText('Title')).toBeDisabled()
  })

  it('puts the freshly uploaded book on a shelf', async () => {
    const shelf = fakeShelf({ id: 3, name: 'To Read', owner_id: 1, editable: true })
    const { user, api } = await uploadAndConfirm({ shelves: [shelf] })
    const id = api.books[0]?.id ?? -1
    const stored = () => api.books.find((each) => each.id === id)
    // Opened and read meanwhile in another tab.
    api.changeElsewhere(id, { progress: 0.3 })

    await user.click(screen.getByRole('button', { name: /Move to Shelf/ }))
    await user.click(await screen.findByRole('menuitem', { name: 'To Read' }))

    await waitFor(() => expect(stored()?.shelf_id).toBe(3))
    expect(stored()?.progress).toBe(0.3)
  })

  it('adds a tag to the freshly uploaded book', async () => {
    const tag = fakeTag({ id: 8, name: 'sci-fi', owner_id: 1, is_global: false, editable: true })
    const { user, api } = await uploadAndConfirm({ tags: [tag] })

    await user.click(screen.getByRole('button', { name: 'Add Tag' }))
    await user.click(await screen.findByRole('menuitemcheckbox', { name: /sci-fi/ }))

    await waitFor(() => expect(api.books[0]?.tag_ids).toEqual([8]))
  })

  it('closes on Done without saving when nothing was changed', async () => {
    const { user, api, onClose } = await uploadAndConfirm({ admin: true })

    await user.click(screen.getByRole('button', { name: 'Done' }))

    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(api.calls.some((call) => call.startsWith('updateBook'))).toBe(false)
  })
})

/** A file whose bytes differ by name, since the fake finds a duplicate by the file's hash. */
function distinctEpub(name: string) {
  return new File([`bytes of ${name}`], name, { type: 'application/epub+zip' })
}

/** The rows of the batch list, in order. */
function batchRows() {
  return within(screen.getByRole('list', { name: 'Files' })).getAllByRole('listitem')
}

/** One row of the batch list, by its place. */
function batchRow(index: number) {
  const row = batchRows()[index]
  if (!row) throw new Error(`The batch list has no row ${index}`)
  return row
}

/** Holds `uploadBook` open until `release` is called, then lets the real fake answer. */
function holdUploads(api: FakeLibraApi) {
  const real = api.uploadBook.bind(api)
  let release: () => void = () => {}
  const gate = new Promise<void>((resolve) => {
    release = resolve
  })
  const spy = vi.spyOn(api, 'uploadBook').mockImplementation(async (file) => {
    await gate
    return real(file)
  })
  return { spy, release: () => release() }
}

describe('AddBookModal, many files', () => {
  it('takes more than one file', () => {
    renderModal()

    expect(screen.getByLabelText(/drag an epub here/i)).toHaveAttribute('multiple')
  })

  it('adds every file and shows a row for each', async () => {
    const user = userEvent.setup()
    const { api } = renderModal()
    const files = ['a.epub', 'b.epub', 'c.epub'].map(distinctEpub)

    await user.upload(screen.getByLabelText(/drag an epub here/i), files)

    await waitFor(() => expect(screen.getAllByText('Added')).toHaveLength(3))
    const rows = batchRows()
    expect(rows).toHaveLength(3)
    for (const [index, name] of ['a.epub', 'b.epub', 'c.epub'].entries()) {
      expect(within(batchRow(index)).getByText(name)).toBeInTheDocument()
    }
    const links = rows.map((row) => within(row).getByRole('link').getAttribute('href'))
    const books = (await api.listBooks({})).items
    expect(links.sort()).toEqual(books.map((book) => bookPath(book.id)).sort())
    expect(api.calls.filter((call) => call === 'uploadBook')).toHaveLength(3)
  })

  it('uploads one file at a time, in order', async () => {
    const user = userEvent.setup()
    const { api } = renderModal()
    const { spy, release } = holdUploads(api)
    const first = distinctEpub('a.epub')
    const second = distinctEpub('b.epub')

    await user.upload(screen.getByLabelText(/drag an epub here/i), [first, second])

    await waitFor(() => expect(within(batchRow(0)).getByText('Adding…')).toBeInTheDocument())
    expect(within(batchRow(1)).getByText('Waiting')).toBeInTheDocument()
    expect(spy).toHaveBeenCalledTimes(1)
    expect(spy).toHaveBeenLastCalledWith(first)

    release()

    await waitFor(() => expect(screen.getAllByText('Added')).toHaveLength(2))
    expect(spy).toHaveBeenCalledTimes(2)
    expect(spy).toHaveBeenLastCalledWith(second)
  })

  it('shows a file the library already has, with a link to it', async () => {
    const user = userEvent.setup()
    renderModal()

    await user.upload(screen.getByLabelText(/drag an epub here/i), [
      epubFile('dune.epub'),
      epubFile('dune-copy.epub'),
    ])

    const second = await waitFor(() => {
      const row = batchRow(1)
      expect(within(row).getByText('Already in your library')).toBeInTheDocument()
      return row
    })
    const addedHref = within(batchRow(0)).getByRole('link').getAttribute('href')
    expect(within(second).getByRole('link')).toHaveAttribute('href', addedHref)
  })

  it('shows a failed file and goes on with the rest', async () => {
    const user = userEvent.setup()
    const { api } = renderModal()
    const real = api.uploadBook.bind(api)
    vi.spyOn(api, 'uploadBook').mockImplementation(async (file) => {
      if (file.name === 'b.epub') throw new ApiError(415, 'Only EPUB files are supported')
      return real(file)
    })

    await user.upload(
      screen.getByLabelText(/drag an epub here/i),
      ['a.epub', 'b.epub', 'c.epub'].map(distinctEpub)
    )

    await waitFor(() => expect(within(batchRow(2)).getByText('Added')).toBeInTheDocument())
    expect(within(batchRow(1)).getByText('Only EPUB files are supported')).toBeInTheDocument()
    expect(within(batchRow(0)).getByText('Added')).toBeInTheDocument()
  })

  it('stops the queue when the window closes', async () => {
    const user = userEvent.setup()
    const { api, unmount } = renderModal()
    const { spy, release } = holdUploads(api)

    await user.upload(
      screen.getByLabelText(/drag an epub here/i),
      ['a.epub', 'b.epub', 'c.epub'].map(distinctEpub)
    )
    await waitFor(() => expect(spy).toHaveBeenCalledTimes(1))

    unmount()
    release()
    await new Promise((resolve) => setTimeout(resolve, 20))

    expect(spy).toHaveBeenCalledTimes(1)
  })

  it('uploads each file once under StrictMode, which starts effects twice', async () => {
    const user = userEvent.setup()
    const { api } = renderModal({ strict: true })

    await user.upload(
      screen.getByLabelText(/drag an epub here/i),
      ['a.epub', 'b.epub'].map(distinctEpub)
    )

    await waitFor(() => expect(screen.getAllByText('Added')).toHaveLength(2))
    expect(api.calls.filter((call) => call === 'uploadBook')).toHaveLength(2)
  })

  it('keeps the one-file flow', async () => {
    const user = userEvent.setup()
    renderModal()

    await user.upload(screen.getByLabelText(/drag an epub here/i), [epubFile()])

    expect(await screen.findByLabelText('Title')).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Files' })).not.toBeInTheDocument()
  })

  it('closes on Done', async () => {
    const user = userEvent.setup()
    const { onClose } = renderModal()

    await user.upload(
      screen.getByLabelText(/drag an epub here/i),
      ['a.epub', 'b.epub'].map(distinctEpub)
    )
    await user.click(await screen.findByRole('button', { name: 'Done' }))

    expect(onClose).toHaveBeenCalled()
  })
})

describe('AddBookModal, one shelf for the batch', () => {
  const sagaShelf = () => fakeShelf({ id: 7, name: 'Dune saga', owner_id: 1 })
  const sharedShelf = () =>
    fakeShelf({ id: 8, name: 'Shared picks', owner_id: 2, visibility: 'public' })

  /** Every book in the fake, with the shelf it sits on. */
  async function shelvesOfBooks(api: FakeLibraApi) {
    const { items } = await api.listBooks({})
    return items.map((book) => book.shelf_id)
  }

  function shelfWrites(api: FakeLibraApi) {
    return api.calls.filter((call) => call.startsWith('setBookState'))
  }

  async function addFiles(user: ReturnType<typeof userEvent.setup>, files: File[]) {
    await user.upload(screen.getByLabelText(/drag an epub here/i), files)
  }

  it('lists only my own shelves, with No shelf first', async () => {
    const user = userEvent.setup()
    renderModal({ shelves: [sagaShelf(), sharedShelf()] })

    await addFiles(user, ['a.epub', 'b.epub'].map(distinctEpub))

    const select = await screen.findByRole('combobox', { name: 'Shelf' })
    await waitFor(() =>
      expect(
        within(select)
          .getAllByRole('option')
          .map((o) => o.textContent)
      ).toEqual(['No shelf', 'Dune saga'])
    )
  })

  it('puts each added book on the chosen shelf', async () => {
    const user = userEvent.setup()
    const { api } = renderModal({ shelves: [sagaShelf()] })
    const { release } = holdUploads(api)

    await addFiles(user, ['a.epub', 'b.epub'].map(distinctEpub))
    await user.selectOptions(await screen.findByRole('combobox', { name: 'Shelf' }), 'Dune saga')
    release()

    await waitFor(async () => expect(await shelvesOfBooks(api)).toEqual([7, 7]))
  })

  it('moves the books already added when the shelf changes', async () => {
    const user = userEvent.setup()
    const { api } = renderModal({ shelves: [sagaShelf()] })

    await addFiles(user, ['a.epub', 'b.epub'].map(distinctEpub))
    await waitFor(() => expect(screen.getAllByText('Added')).toHaveLength(2))
    expect(await shelvesOfBooks(api)).toEqual([null, null])

    await user.selectOptions(screen.getByRole('combobox', { name: 'Shelf' }), 'Dune saga')

    await waitFor(async () => expect(await shelvesOfBooks(api)).toEqual([7, 7]))
  })

  it('takes the books off the shelf on No shelf', async () => {
    const user = userEvent.setup()
    const { api } = renderModal({ shelves: [sagaShelf()] })
    const select = () => screen.getByRole('combobox', { name: 'Shelf' })

    await addFiles(user, ['a.epub', 'b.epub'].map(distinctEpub))
    await user.selectOptions(select(), 'Dune saga')
    await waitFor(async () => expect(await shelvesOfBooks(api)).toEqual([7, 7]))

    await user.selectOptions(select(), 'No shelf')

    await waitFor(async () => expect(await shelvesOfBooks(api)).toEqual([null, null]))
  })

  it('uses the shelf chosen while a file is uploading', async () => {
    const user = userEvent.setup()
    const { api } = renderModal({ shelves: [sagaShelf()] })
    const { spy, release } = holdUploads(api)

    await addFiles(user, ['a.epub', 'b.epub'].map(distinctEpub))
    await waitFor(() => expect(spy).toHaveBeenCalledTimes(1))
    await user.selectOptions(screen.getByRole('combobox', { name: 'Shelf' }), 'Dune saga')
    release()

    await waitFor(() => expect(screen.getAllByText('Added')).toHaveLength(2))
    await waitFor(async () => expect(await shelvesOfBooks(api)).toEqual([7, 7]))
  })

  it('never moves a book the library already had', async () => {
    const user = userEvent.setup()
    const { api } = renderModal({ shelves: [sagaShelf()] })
    const { release } = holdUploads(api)

    await addFiles(user, [epubFile('dune.epub'), epubFile('dune-copy.epub')])
    await user.selectOptions(await screen.findByRole('combobox', { name: 'Shelf' }), 'Dune saga')
    release()

    await screen.findByText('Already in your library')
    await waitFor(() => expect(shelfWrites(api)).toHaveLength(1))
    await new Promise((resolve) => setTimeout(resolve, 20))
    expect(shelfWrites(api)).toHaveLength(1)
  })

  it('shows when a book was added but not shelved', async () => {
    const user = userEvent.setup()
    const { api } = renderModal({ shelves: [sagaShelf()] })
    const refusal = new ApiError(404, 'Shelf not found')
    vi.spyOn(api, 'setBookState').mockRejectedValue(refusal)

    await addFiles(user, ['a.epub', 'b.epub'].map(distinctEpub))
    await waitFor(() => expect(screen.getAllByText('Added')).toHaveLength(2))
    await user.selectOptions(screen.getByRole('combobox', { name: 'Shelf' }), 'Dune saga')

    expect(await screen.findAllByText(`Not put on the shelf: ${messageFor(refusal)}`)).toHaveLength(
      2
    )
    expect(within(batchRow(0)).getByText('Added')).toBeInTheDocument()
  })
})

describe('AddBookModal, batch review fixes', () => {
  it('ends on the last shelf chosen, even when an older write finishes last', async () => {
    const user = userEvent.setup()
    const { api } = renderModal({ shelves: [fakeShelf({ id: 7, name: 'Dune saga', owner_id: 1 })] })
    await user.upload(screen.getByLabelText(/drag an epub here/i), [
      distinctEpub('a.epub'),
      distinctEpub('b.epub'),
    ])
    await waitFor(() => expect(screen.getAllByText('Added')).toHaveLength(2))

    const real = api.setBookState.bind(api)
    const pending: (() => void)[] = []
    vi.spyOn(api, 'setBookState').mockImplementation(
      (id, state) =>
        new Promise((resolve, reject) => {
          pending.push(() => void real(id, state).then(resolve, reject))
        })
    )
    const select = screen.getByRole('combobox', { name: 'Shelf' })
    await user.selectOptions(select, 'Dune saga')
    await user.selectOptions(select, 'No shelf')

    // Answer the newest writes first, so an older write is the last to land.
    for (let round = 0; round < 10 && pending.length > 0; round++) {
      while (pending.length > 0) pending.pop()?.()
      await new Promise((resolve) => setTimeout(resolve, 10))
    }

    const { items } = await api.listBooks({})
    expect(items.map((book) => book.shelf_id)).toEqual([null, null])
  })

  it('shows a title as plain text until the batch is finished, so a click cannot stop it', async () => {
    const user = userEvent.setup()
    const { api } = renderModal()
    const real = api.uploadBook.bind(api)
    let release: () => void = () => {}
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    vi.spyOn(api, 'uploadBook').mockImplementation(async (file) => {
      if (file.name === 'b.epub') await gate
      return real(file)
    })

    await user.upload(screen.getByLabelText(/drag an epub here/i), [
      distinctEpub('a.epub'),
      distinctEpub('b.epub'),
    ])

    await waitFor(() => expect(within(batchRow(0)).getByText('Added')).toBeInTheDocument())
    expect(within(batchRow(0)).queryByRole('link')).not.toBeInTheDocument()

    release()
    await waitFor(() => expect(within(batchRow(1)).getByText('Added')).toBeInTheDocument())
    expect(within(batchRow(0)).getByRole('link')).toBeInTheDocument()
  })
})
