import {
  EXPERIMENT_METHODS,
  type ExperimentOverview,
  type ExperimentPassage,
  type ExperimentQuestion,
  type ExperimentSearchRequest,
  type ExperimentSearchResult,
} from './types'

/** What the fake's experiment page holds; every part settable mid-test. */
export interface FakeExperiment {
  overview: ExperimentOverview
  questions: ExperimentQuestion[]
  /** Answers a search that passed the server's checks; by default, one passage per method. */
  answer: (request: ExperimentSearchRequest) => ExperimentSearchResult
}

/** A small overview with every part filled in, as the server sends it for a finished run. */
export function fakeExperimentOverview(
  overrides: Partial<ExperimentOverview> = {}
): ExperimentOverview {
  const methods = [...EXPERIMENT_METHODS]
  return {
    available: true,
    problem: null,
    methods,
    text_methods: ['bm25', 'dense', 'bm25+dense'],
    protocol: {
      protocol: 'v1',
      run: '2026-11-27-main',
      run_date: '2026-11-27',
      git_commit: '2abdf46',
      chunker_version: 1,
      embedding_model: 'BAAI/bge-base-en-v1.5',
      descriptor_model: 'deepseek-v4-pro',
      prompt_version: 'v1',
      chunk_descriptors: 8,
      question_descriptors: 5,
      depth: 100,
      rrf_k: 60,
      k_values: [5, 10],
      mrr_k: 10,
      resamples: 10000,
      seed: 20261122,
      confidence: 0.95,
      alpha: 0.05,
      chunk_prompt: 'Write 8 descriptors of the passage.',
      question_prompt: 'Write 5 descriptors of the question.',
    },
    books: [
      {
        file: 'a.epub',
        title: 'A Novel',
        author: 'An Author',
        genre: 'fiction',
        book_id: 1,
        indexed: true,
        descriptors: true,
      },
      {
        file: 'b.epub',
        title: 'Some Essays',
        author: 'Another Author',
        genre: 'non-fiction',
        book_id: null,
        indexed: false,
        descriptors: false,
      },
    ],
    summary: methods.flatMap((method, i) =>
      ['all', 'hand', 'drafted'].map((set) => ({
        method,
        set,
        genre: 'all',
        questions: set === 'hand' ? 40 : set === 'drafted' ? 375 : 415,
        recall_5: 0.5 + i / 20,
        recall_10: 0.6 + i / 20,
        mrr_10: 0.4 + i / 20,
      }))
    ),
    tests: [
      {
        name: 'H1 fiction',
        family: 'main',
        comparison: 'dense+descriptors vs dense, fiction',
        questions: 208,
        difference: -0.014,
        low: -0.082,
        high: 0.053,
        p: 0.8,
        p_holm: 1,
      },
      {
        name: 'H2 fiction',
        family: 'main',
        comparison: 'dense+descriptors vs bm25+dense, fiction',
        questions: 208,
        difference: -0.168,
        low: -0.231,
        high: -0.106,
        p: 0.0002,
        p_holm: 0.001,
      },
      {
        name: 'H4',
        family: 'secondary',
        comparison: 'H1 gain on interpretive vs on factual',
        questions: 415,
        difference: 0.078,
        low: -0.014,
        high: 0.17,
        p: 0.12,
        p_holm: null,
      },
    ],
    recall: methods.flatMap((method, i) =>
      ['all', 'fiction', 'non-fiction'].map((genre) => ({
        method,
        genre,
        questions: genre === 'all' ? 415 : 208,
        recall: 0.6 + i / 20,
        low: 0.55 + i / 20,
        high: 0.65 + i / 20,
      }))
    ),
    curves: methods.flatMap((method, i) =>
      ['all', 'hand', 'drafted'].map((set) => ({
        method,
        set,
        values: Array.from({ length: 20 }, (_, k) => Math.min(1, 0.3 + i / 20 + k / 40)),
      }))
    ),
    search: {
      librarian_on: true,
      llm_connected: true,
      model_loaded: true,
      books_found: 1,
      books_indexed: 1,
      books_described: 1,
    },
    ...overrides,
  }
}

export function fakeExperimentQuestions(): ExperimentQuestion[] {
  return [
    {
      id: 'hand-002',
      set: 'hand',
      genre: 'fiction',
      kind: 'factual',
      text: 'Who opened the door?',
      title: 'A Novel',
    },
    {
      id: 'draft-001',
      set: 'drafted',
      genre: 'non-fiction',
      kind: 'interpretive',
      text: 'Why does the author doubt progress?',
      title: 'Some Essays',
    },
  ]
}

function passage(rank: number, source: boolean): ExperimentPassage {
  return {
    rank,
    chunk_id: 100 + rank,
    book_id: 1,
    title: 'A Novel',
    author: 'An Author',
    chapter_title: 'Chapter 1',
    excerpt: source ? 'The source passage.' : `Passage ${rank}.`,
    source,
  }
}

/** One passage per method, the source first when the question is one of the run's. */
export function fakeExperimentAnswer(request: ExperimentSearchRequest): ExperimentSearchResult {
  const fromRun = request.question_id !== undefined
  return {
    question: request.question ?? 'Who opened the door?',
    question_id: request.question_id ?? null,
    source: fromRun ? { ...passage(1, true), rank: null } : null,
    descriptors: ['door opened', 'a visitor'],
    descriptors_note: null,
    results: (request.methods ?? [...EXPERIMENT_METHODS]).map((method) => ({
      method,
      passages: [passage(1, fromRun)],
      source_rank: fromRun ? 1 : null,
      run_rank: fromRun ? 2 : null,
      error: null,
    })),
  }
}
