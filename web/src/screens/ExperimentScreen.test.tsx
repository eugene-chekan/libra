import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { fakeExperimentAnswer, fakeExperimentOverview } from '../api/fakeExperiment'
import { fakeUser, FakeLibraApi } from '../api/FakeLibraApi'
import { ApiError } from '../api/errors'
import type { ExperimentSearchRequest, ExperimentTest } from '../api/types'
import { searchStateLines } from '../experiment/ExperimentSearch'
import { createQueryClient } from '../queryClient'
import { ExperimentScreen, verdict } from './ExperimentScreen'

type Options = NonNullable<ConstructorParameters<typeof FakeLibraApi>[0]>

function renderScreen(overrides: Omit<Options, 'users' | 'signedInAs'> = {}) {
  const reader = fakeUser()
  const api = new FakeLibraApi({ users: [reader], signedInAs: reader, ...overrides })
  render(
    <ApiProvider api={api}>
      <QueryClientProvider client={createQueryClient()}>
        <MemoryRouter>
          <ExperimentScreen />
        </MemoryRouter>
      </QueryClientProvider>
    </ApiProvider>
  )
  return api
}

/** Records each search the screen sends, and answers it as the default fake does. */
function recording(): { requests: ExperimentSearchRequest[]; answer: typeof fakeExperimentAnswer } {
  const requests: ExperimentSearchRequest[] = []
  return {
    requests,
    answer: (request) => {
      requests.push(request)
      return fakeExperimentAnswer(request)
    },
  }
}

describe('ExperimentScreen', () => {
  it('shows the design, the settings and the findings', async () => {
    renderScreen()

    expect(await screen.findByRole('heading', { name: 'Experiment', level: 1 })).toBeVisible()
    const design = screen.getByRole('region', { name: 'Design' })
    expect(within(design).getByText('415')).toBeInTheDocument()
    expect(within(design).getByRole('rowheader', { name: /dense\+descriptors/ })).toBeVisible()
    const settings = screen.getByRole('region', { name: 'Settings' })
    expect(within(settings).getByText('BAAI/bge-base-en-v1.5')).toBeVisible()
    expect(within(settings).getByText('10,000')).toBeVisible()
    const results = screen.getByRole('region', { name: 'Results' })
    // The fake makes `all` the best method.
    expect(within(results).getByText(/The best method is/)).toHaveTextContent('all')
    expect(
      within(results).getByText(/H2 fiction/, { selector: 'strong' }).parentElement
    ).toHaveTextContent('significantly worse, -16.8 points')
  })

  it('draws both charts with a legend', async () => {
    renderScreen()

    expect(
      await screen.findByRole('img', { name: /recall@10 of each method by genre/ })
    ).toBeInTheDocument()
    expect(screen.getByRole('img', { name: /recall at k from 1 to 20/ })).toBeInTheDocument()
    expect(screen.getAllByText('non-fiction').length).toBeGreaterThan(0)
  })

  it('shows the scores of the chosen question set', async () => {
    const user = userEvent.setup()
    renderScreen({
      experiment: {
        overview: fakeExperimentOverview({
          summary: [
            {
              method: 'bm25',
              set: 'all',
              genre: 'all',
              questions: 415,
              recall_5: 0.1,
              recall_10: 0.2,
              mrr_10: 0.3,
            },
            {
              method: 'bm25',
              set: 'hand',
              genre: 'all',
              questions: 40,
              recall_5: 0.95,
              recall_10: 0.975,
              mrr_10: 0.866,
            },
          ],
        }),
      },
    })
    expect(await screen.findByText('0.200')).toBeVisible()
    expect(screen.queryByText('0.975')).not.toBeInTheDocument()

    await user.click(screen.getByRole('radio', { name: 'Hand-written' }))

    expect(screen.getByText('0.975')).toBeVisible()
    expect(screen.queryByText('0.200')).not.toBeInTheDocument()
  })

  it('says why when the saved results cannot be read, and shows no results', async () => {
    renderScreen({
      experiment: {
        overview: fakeExperimentOverview({
          available: false,
          problem: 'LIBRA_EXPERIMENT_DIR is not set.',
          protocol: null,
          summary: [],
        }),
      },
    })

    expect(await screen.findByRole('status')).toHaveTextContent('LIBRA_EXPERIMENT_DIR is not set.')
    expect(screen.queryByRole('region', { name: 'Results' })).not.toBeInTheDocument()
    expect(screen.queryByRole('region', { name: 'Try the search' })).not.toBeInTheDocument()
  })

  it('searches a run question with the chosen methods, and shows the source and its ranks', async () => {
    const user = userEvent.setup()
    const { requests, answer } = recording()
    renderScreen({ experiment: { answer } })
    await screen.findByRole('region', { name: 'Try the search' })

    await screen.findByRole('option', { name: /draft-001/ })
    await user.selectOptions(screen.getByLabelText(/^Question \(/), 'draft-001')
    await user.click(screen.getByRole('checkbox', { name: 'descriptors' }))
    await user.clear(screen.getByLabelText('Passages for each method'))
    await user.type(screen.getByLabelText('Passages for each method'), '3')
    await user.click(screen.getByRole('button', { name: 'Search' }))

    const result = await screen.findByRole('region', { name: 'Search results' })
    expect(requests).toEqual([
      {
        question_id: 'draft-001',
        methods: ['bm25', 'dense', 'bm25+dense', 'dense+descriptors', 'all'],
        count: 3,
      },
    ])
    expect(within(result).getByText(/the question was written on it/)).toBeVisible()
    const bm25 = within(result).getByRole('article', { name: 'bm25' })
    expect(within(bm25).getByText('Source: rank 1 now, rank 2 in the run')).toBeVisible()
    expect(within(result).queryByRole('article', { name: 'descriptors' })).not.toBeInTheDocument()
    expect(within(result).getByText('door opened')).toBeVisible()
  })

  it('filters the run questions by their words', async () => {
    const user = userEvent.setup()
    renderScreen()
    const picker = await screen.findByLabelText(/^Question \(2 of 2\)/)

    await user.type(screen.getByLabelText('Filter by words, book or id'), 'progress')

    expect(screen.getByLabelText(/^Question \(1 of 2\)/)).toBe(picker)
    expect(picker).toHaveValue('draft-001')
  })

  it('searches a typed question, and needs words first', async () => {
    const user = userEvent.setup()
    const { requests, answer } = recording()
    renderScreen({ experiment: { answer } })
    await user.click(await screen.findByRole('radio', { name: 'My own question' }))
    expect(screen.getByRole('button', { name: 'Search' })).toBeDisabled()

    await user.type(screen.getByLabelText(/Your question/), '  Who knocked?  ')
    await user.click(screen.getByRole('button', { name: 'Search' }))

    await screen.findByRole('region', { name: 'Search results' })
    expect(requests[0]).toMatchObject({ question: 'Who knocked?', count: 5 })
    expect(screen.queryByText(/^Source: rank/)).not.toBeInTheDocument()
  })

  it('shows a method that could not run, and a refused search', async () => {
    const user = userEvent.setup()
    let refuse = false
    renderScreen({
      experiment: {
        answer: (request) => {
          if (refuse) throw new ApiError(422, 'unknown method')
          const result = fakeExperimentAnswer(request)
          result.results[0] = {
            ...result.results[0]!,
            passages: [],
            error: 'The embedding model is not loaded.',
          }
          return result
        },
      },
    })
    await user.click(await screen.findByRole('button', { name: 'Search' }))
    expect(await screen.findByText('The embedding model is not loaded.')).toBeVisible()

    refuse = true
    await user.click(screen.getByRole('button', { name: 'Search' }))

    expect(await screen.findByRole('alert')).toBeVisible()
  })

  it('refuses a passage count out of range before asking the server', async () => {
    const user = userEvent.setup()
    renderScreen()
    const count = await screen.findByLabelText('Passages for each method')

    await user.clear(count)
    await user.type(count, '21')

    expect(screen.getByText('Choose from 1 to 20 passages.')).toBeVisible()
    expect(screen.getByRole('button', { name: 'Search' })).toBeDisabled()
  })

  it('lists the books and links the ones in this library', async () => {
    renderScreen()
    const books = await screen.findByRole('region', { name: 'Books' })

    expect(within(books).getByRole('link', { name: 'A Novel' })).toHaveAttribute('href', '/books/1')
    expect(within(books).queryByRole('link', { name: 'Some Essays' })).not.toBeInTheDocument()
  })
})

describe('verdict', () => {
  const test: ExperimentTest = {
    name: 'H',
    family: 'main',
    comparison: '',
    questions: 1,
    difference: 0.1,
    low: 0,
    high: 0.2,
    p: 0.01,
    p_holm: 0.04,
  }

  it('reads the corrected p-value when there is one, and the plain one otherwise', () => {
    expect(verdict(test, 0.05)).toBe('Significantly better')
    expect(verdict({ ...test, p_holm: 0.06 }, 0.05)).toBe('No significant difference')
    expect(verdict({ ...test, p_holm: null, difference: -0.1 }, 0.05)).toBe('Significantly worse')
  })
})

describe('searchStateLines', () => {
  const overview = fakeExperimentOverview()

  it('says what to do when no book is uploaded and the librarian is off', () => {
    const lines = searchStateLines({
      ...overview,
      search: {
        ...overview.search,
        books_found: 0,
        books_indexed: 0,
        books_described: 0,
        librarian_on: false,
        llm_connected: false,
      },
    })

    expect(lines[0]).toBe('0 of 2 test books are in this library: 0 indexed, 0 with descriptors.')
    expect(lines.join(' ')).toMatch(/experiment-corpus-v1/)
    expect(lines.join(' ')).toMatch(/Only bm25 works/)
    expect(lines.join(' ')).toMatch(/No LLM key is set/)
  })

  it('tells indexing apart from loading descriptors', () => {
    const indexing = { ...overview.search, books_found: 2, books_indexed: 1, books_described: 0 }
    const describing = { ...indexing, books_indexed: 2 }

    expect(searchStateLines({ ...overview, search: indexing }).join(' ')).toMatch(
      /indexing the books/
    )
    expect(searchStateLines({ ...overview, search: describing }).join(' ')).toMatch(
      /loading the experiment’s descriptors/
    )
  })
})
