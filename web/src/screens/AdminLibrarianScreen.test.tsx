import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { fakeBook, fakeUser, FakeLibraApi } from '../api/FakeLibraApi'
import { MAX_PASSAGES } from '../api/types'
import { createQueryClient } from '../queryClient'
import { AdminLibrarianScreen } from './AdminLibrarianScreen'

type Options = NonNullable<ConstructorParameters<typeof FakeLibraApi>[0]>

function renderScreen(overrides: Omit<Options, 'users' | 'signedInAs'> = {}) {
  const admin = fakeUser({ is_admin: true })
  const api = new FakeLibraApi({ users: [admin], signedInAs: admin, ...overrides })
  render(
    <ApiProvider api={api}>
      <QueryClientProvider client={createQueryClient()}>
        <MemoryRouter>
          <AdminLibrarianScreen />
        </MemoryRouter>
      </QueryClientProvider>
    </ApiProvider>
  )
  return api
}

const READY = { librarian_enabled: true, llm_api_key: 'sk-stored' }

describe('AdminLibrarianScreen', () => {
  it('turns the librarian on, and then says the key is missing', async () => {
    const user = userEvent.setup()
    const api = renderScreen()
    expect(await screen.findByText(/The librarian is off/)).toBeInTheDocument()

    await user.click(screen.getByRole('checkbox', { name: 'The librarian is on' }))

    expect(await screen.findByText('Turned on.')).toBeInTheDocument()
    expect(api.settings.librarian_enabled).toBe(true)
    expect(await screen.findByText(/no LLM API key is set/)).toBeInTheDocument()
  })

  it('saves a key without ever showing it, and removes it', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ settings: READY })
    expect(await screen.findByText(/A key is set/)).toBeInTheDocument()
    expect(screen.queryByDisplayValue('sk-stored')).not.toBeInTheDocument()

    await user.type(screen.getByLabelText('API key'), 'sk-new')
    await user.click(screen.getByRole('button', { name: 'Save key' }))

    expect(await screen.findByText('Key saved.')).toBeInTheDocument()
    expect(api.settings.llm_api_key).toBe('sk-new')
    expect(screen.getByLabelText('API key')).toHaveValue('')

    await user.click(screen.getByRole('button', { name: 'Remove key' }))
    expect(await screen.findByText('Key removed.')).toBeInTheDocument()
    expect(api.settings.llm_api_key).toBeNull()
    expect(await screen.findByText('No key is set.')).toBeInTheDocument()
  })

  it('saves the model, and shows the refusal of an empty one', async () => {
    const user = userEvent.setup()
    const api = renderScreen()
    const field = await screen.findByLabelText('Model')
    expect(field).toHaveValue('deepseek-v4-pro')

    await user.clear(field)
    await user.click(screen.getByRole('button', { name: 'Save model' }))
    expect(await screen.findByText(/refused value for: llm_model/)).toBeInTheDocument()

    await user.type(field, 'another-model')
    await user.click(screen.getByRole('button', { name: 'Save model' }))
    expect(await screen.findByText('Model saved.')).toBeInTheDocument()
    expect(api.settings.llm_model).toBe('another-model')
  })

  it('sets how many passages a reply shows, within its range', async () => {
    const user = userEvent.setup()
    const api = renderScreen()
    const field = await screen.findByLabelText('Passages')
    expect(field).toHaveValue(3)

    await user.clear(field)
    await user.type(field, String(MAX_PASSAGES + 1))
    await user.click(screen.getByRole('button', { name: 'Save' }))
    // The field's own range stops the form; the server's rule is tested on the fake.
    expect(api.calls).not.toContain('updateSettings')
    expect(field).toBeInvalid()

    await user.clear(field)
    await user.type(field, '5')
    await user.click(screen.getByRole('button', { name: 'Save' }))
    expect(await screen.findByText('Saved.')).toBeInTheDocument()
    expect(api.settings.librarian_passages).toBe(5)
  })

  it('shows the search method in use, and changes it', async () => {
    const user = userEvent.setup()
    const api = renderScreen()
    expect(await screen.findByRole('radio', { name: /^bm25\+dense/ })).toBeChecked()

    await user.click(screen.getByRole('radio', { name: /^bm25 —/ }))

    expect(await screen.findByText('Now searching with bm25.')).toBeInTheDocument()
    expect(api.settings.librarian_method).toBe('bm25')
    expect(screen.getByRole('radio', { name: /^bm25 —/ })).toBeChecked()
  })

  it('offers dense+descriptors only while an LLM key is stored', async () => {
    renderScreen()
    expect(await screen.findByRole('radio', { name: /^bm25\+dense/ })).toBeInTheDocument()
    expect(screen.queryByRole('radio', { name: /^dense\+descriptors/ })).not.toBeInTheDocument()
  })

  it('offers dense+descriptors once an LLM key is stored', async () => {
    renderScreen({ settings: READY })
    expect(await screen.findByRole('radio', { name: /^dense\+descriptors/ })).toBeInTheDocument()
  })

  it('shows the indexing progress, each failed book with its reason, and retries', async () => {
    const user = userEvent.setup()
    const dune = fakeBook({ title: 'Dune' })
    const api = renderScreen({
      books: [dune, fakeBook(), fakeBook()],
      settings: READY,
      librarian: {
        state: 'indexing',
        indexed: 1,
        current_book: 'Emma',
        failures: [
          {
            book_id: dune.id,
            title: 'Dune',
            reason: 'it has no body text to search',
            failed_at: '',
          },
        ],
      },
    })

    expect(await screen.findByText(/1 of 3 books ready/)).toBeInTheDocument()
    const tile = (label: string) => screen.getByText(label).closest('div')
    expect(tile('Indexed')).toHaveTextContent('1')
    expect(tile('Waiting')).toHaveTextContent('1')
    expect(tile('Failed')).toHaveTextContent('1')
    expect(screen.getByText('Now indexing: Emma')).toBeInTheDocument()
    const failures = screen.getByRole('list', { name: 'Books that could not be indexed' })
    expect(failures).toHaveTextContent('it has no body text to search')
    expect(screen.getByRole('link', { name: 'Dune' })).toHaveAttribute('href', `/books/${dune.id}`)

    await user.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Trying again.')).toBeInTheDocument()
    expect(api.calls).toContain('retryLibrarian')
  })

  it('shows the model error, and offers a retry, when the model failed to load', async () => {
    renderScreen({
      settings: READY,
      librarian: { state: 'model_failed', model_error: 'RuntimeError: no network' },
    })

    expect(await screen.findByText('RuntimeError: no network')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })

  it('offers no retry when nothing failed', async () => {
    renderScreen({ settings: READY })

    expect(await screen.findByText(/every book is indexed/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeInTheDocument()
  })
})
