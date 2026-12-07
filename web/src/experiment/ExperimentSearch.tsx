import { useId, useMemo, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { messageFor } from '../api/errors'
import {
  EXPERIMENT_METHODS,
  MAX_EXPERIMENT_PASSAGES,
  type ExperimentMethod,
  type ExperimentMethodResult,
  type ExperimentOverview,
  type ExperimentPassage,
  type ExperimentSearchRequest,
  type ExperimentSearchResult,
} from '../api/types'
import { bookPath } from '../routes'
import { Icon } from '../widgets/Icon'
import { METHOD_COLOURS } from './methods'
import { useExperimentQuestions, useExperimentSearch } from './useExperiment'
import styles from './Experiment.module.css'

const DEFAULT_COUNT = 5

/** What live search can use now, and what is missing, in plain lines. */
export function searchStateLines(overview: ExperimentOverview): string[] {
  const { search, books } = overview
  const lines = [
    `${search.books_found} of ${books.length} test books are in this library: ${search.books_indexed} indexed, ${search.books_described} with descriptors.`,
  ]
  if (search.books_found === 0) {
    lines.push(
      'Upload the books of the GitHub release experiment-corpus-v1 to search them here. The librarian then indexes them and loads their descriptors.'
    )
  }
  if (!search.librarian_on) {
    lines.push(
      'Only bm25 works while the librarian is off: the other methods need its embedding model. An admin can turn it on in the settings.'
    )
  } else if (search.books_indexed < search.books_found) {
    lines.push(
      'The librarian is indexing the books; it loads their descriptors next. This page updates itself.'
    )
  } else if (search.books_described < search.books_indexed) {
    lines.push('The librarian is loading the experiment’s descriptors; this page updates itself.')
  }
  if (!search.llm_connected) {
    lines.push('No LLM key is set, so a typed question gets no descriptors.')
  }
  return lines
}

/** Search the experiment's books with any of the six methods, side by side. */
export function ExperimentSearch({ overview }: { overview: ExperimentOverview }) {
  const questions = useExperimentQuestions()
  const search = useExperimentSearch()
  const [mode, setMode] = useState<'run' | 'typed'>('run')
  const [filter, setFilter] = useState('')
  const [questionId, setQuestionId] = useState<string | null>(null)
  const [typed, setTyped] = useState('')
  const [methods, setMethods] = useState<ExperimentMethod[]>([...EXPERIMENT_METHODS])
  const [count, setCount] = useState(String(DEFAULT_COUNT))
  const ids = { filter: useId(), pick: useId(), typed: useId(), count: useId() }

  const shown = useMemo(() => {
    const words = filter.trim().toLowerCase()
    return (questions.data ?? []).filter((q) =>
      `${q.id} ${q.title} ${q.text}`.toLowerCase().includes(words)
    )
  }, [questions.data, filter])
  const picked = questionId ?? shown[0]?.id ?? null
  const passages = Number(count)
  const countValid =
    Number.isInteger(passages) && passages >= 1 && passages <= MAX_EXPERIMENT_PASSAGES
  const ready =
    methods.length > 0 && countValid && (mode === 'run' ? picked !== null : typed.trim() !== '')

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!ready) return
    const request: ExperimentSearchRequest =
      mode === 'run'
        ? { question_id: picked ?? undefined, methods, count: passages }
        : { question: typed.trim(), methods, count: passages }
    search.mutate(request)
  }

  function pickRandom() {
    const pool = shown.length ? shown : (questions.data ?? [])
    const chosen = pool[Math.floor(Math.random() * pool.length)]
    if (chosen) setQuestionId(chosen.id)
  }

  function toggle(method: ExperimentMethod, on: boolean) {
    setMethods((current) =>
      EXPERIMENT_METHODS.filter((m) => (m === method ? on : current.includes(m)))
    )
  }

  return (
    <>
      <ul className={styles.notes}>
        {searchStateLines(overview).map((line) => (
          <li key={line}>{line}</li>
        ))}
      </ul>
      <form className={styles.searchForm} onSubmit={submit}>
        <fieldset className={styles.fieldset}>
          <legend className={styles.legendTitle}>Question</legend>
          <label className={styles.choice}>
            <input
              type="radio"
              name="question-mode"
              checked={mode === 'run'}
              onChange={() => setMode('run')}
            />{' '}
            One of the run’s questions: its source passage and its rank in the run are shown too
          </label>
          <label className={styles.choice}>
            <input
              type="radio"
              name="question-mode"
              checked={mode === 'typed'}
              onChange={() => setMode('typed')}
            />{' '}
            My own question
          </label>

          {mode === 'run' ? (
            <div className={styles.pickRow}>
              <label className={styles.fieldLabel} htmlFor={ids.filter}>
                Filter by words, book or id
              </label>
              <input
                id={ids.filter}
                className={styles.input}
                value={filter}
                onChange={(event) => {
                  setFilter(event.target.value)
                  setQuestionId(null)
                }}
              />
              <label className={styles.fieldLabel} htmlFor={ids.pick}>
                Question ({shown.length} of {questions.data?.length ?? 0})
              </label>
              <div className={styles.inline}>
                <select
                  id={ids.pick}
                  className={styles.select}
                  value={picked ?? ''}
                  onChange={(event) => setQuestionId(event.target.value)}
                  disabled={!shown.length}
                >
                  {shown.map((q) => (
                    <option key={q.id} value={q.id}>
                      {q.id} · {q.title} · {q.text}
                    </option>
                  ))}
                </select>
                <button type="button" className={styles.secondary} onClick={pickRandom}>
                  Random question
                </button>
              </div>
              {questions.isError && <p className={styles.error}>{messageFor(questions.error)}</p>}
            </div>
          ) : (
            <div className={styles.pickRow}>
              <label className={styles.fieldLabel} htmlFor={ids.typed}>
                Your question about the 40 books
              </label>
              <textarea
                id={ids.typed}
                className={styles.textarea}
                rows={2}
                maxLength={1000}
                value={typed}
                onChange={(event) => setTyped(event.target.value)}
              />
            </div>
          )}
        </fieldset>

        <fieldset className={styles.fieldset}>
          <legend className={styles.legendTitle}>Methods</legend>
          <div className={styles.methodChoices}>
            {EXPERIMENT_METHODS.map((method) => (
              <label key={method} className={styles.choice}>
                <input
                  type="checkbox"
                  checked={methods.includes(method)}
                  onChange={(event) => toggle(method, event.target.checked)}
                />{' '}
                <span
                  className={styles.swatch}
                  style={{ background: METHOD_COLOURS[method] }}
                  aria-hidden="true"
                />
                {method}
              </label>
            ))}
          </div>
        </fieldset>

        <div className={styles.inline}>
          <label className={styles.fieldLabel} htmlFor={ids.count}>
            Passages for each method
          </label>
          <input
            id={ids.count}
            className={styles.countInput}
            type="number"
            min={1}
            max={MAX_EXPERIMENT_PASSAGES}
            value={count}
            onChange={(event) => setCount(event.target.value)}
          />
          <button type="submit" className={styles.primary} disabled={!ready || search.isPending}>
            <Icon name="search" size={14} />
            {search.isPending ? 'Searching…' : 'Search'}
          </button>
        </div>
        {!countValid && (
          <p className={styles.error}>Choose from 1 to {MAX_EXPERIMENT_PASSAGES} passages.</p>
        )}
      </form>

      {search.isError && (
        <p className={styles.error} role="alert">
          {messageFor(search.error)}
        </p>
      )}
      {search.data && <SearchResult result={search.data} />}
    </>
  )
}

function SearchResult({ result }: { result: ExperimentSearchResult }) {
  return (
    <section className={styles.result} aria-label="Search results">
      <p className={styles.asked}>
        {result.question_id && <span className={styles.badge}>{result.question_id}</span>}
        {result.question}
      </p>
      {result.descriptors && (
        <div className={styles.descriptors}>
          <span className={styles.fieldLabel}>The question’s descriptors</span>
          <ul className={styles.chips}>
            {result.descriptors.map((descriptor) => (
              <li key={descriptor} className={styles.chip}>
                {descriptor}
              </li>
            ))}
          </ul>
        </div>
      )}
      {result.descriptors_note && <p className={styles.note}>{result.descriptors_note}</p>}
      {result.source && (
        <div className={styles.source}>
          <span className={styles.fieldLabel}>
            The source passage: the question was written on it
          </span>
          <PassageText passage={result.source} />
        </div>
      )}
      <div className={styles.columns}>
        {result.results.map((method) => (
          <MethodColumn key={method.method} result={method} fromRun={!!result.question_id} />
        ))}
      </div>
    </section>
  )
}

function rankText(rank: number | null): string {
  return rank === null ? 'not in the first 100' : `rank ${rank}`
}

function MethodColumn({ result, fromRun }: { result: ExperimentMethodResult; fromRun: boolean }) {
  return (
    <article className={styles.column} aria-label={result.method}>
      <h4 className={styles.columnTitle}>
        <span
          className={styles.swatch}
          style={{ background: METHOD_COLOURS[result.method as ExperimentMethod] }}
          aria-hidden="true"
        />
        {result.method}
      </h4>
      {fromRun && !result.error && (
        <p className={styles.rank}>
          Source: {rankText(result.source_rank)} now, {rankText(result.run_rank)} in the run
        </p>
      )}
      {result.error ? (
        <p className={styles.note}>{result.error}</p>
      ) : result.passages.length === 0 ? (
        <p className={styles.note}>No passage found.</p>
      ) : (
        <ol className={styles.passages}>
          {result.passages.map((passage) => (
            <li
              key={passage.chunk_id}
              className={passage.source ? styles.sourcePassage : styles.passage}
            >
              <span className={styles.passageRank}>{passage.rank}</span>
              <div>
                {passage.source && <span className={styles.badge}>Source</span>}
                <PassageText passage={passage} />
              </div>
            </li>
          ))}
        </ol>
      )}
    </article>
  )
}

function PassageText({ passage }: { passage: ExperimentPassage }) {
  return (
    <>
      <p className={styles.passageTitle}>
        <Link to={bookPath(passage.book_id)}>{passage.title}</Link>
        {passage.chapter_title && <span> · {passage.chapter_title}</span>}
      </p>
      <p className={styles.excerpt}>{passage.excerpt}</p>
    </>
  )
}
