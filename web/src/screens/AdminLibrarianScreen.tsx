import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { messageFor } from '../api/errors'
import {
  MAX_PASSAGES,
  type InstanceSettingsPatch,
  type LibrarianMethod,
  type LibrarianProgress,
} from '../api/types'
import { adminStateText } from '../librarian/librarianState'
import {
  useInstanceSettings,
  useLibrarianProgress,
  useRetryLibrarian,
  useUpdateSettings,
} from '../librarian/useLibrarianSettings'
import { bookPath } from '../routes'
import { ErrorBlock } from '../widgets/ErrorBlock'
import { Icon } from '../widgets/Icon'
import { SkeletonDelay, SkeletonRows } from '../widgets/Skeleton'
import styles from './AdminLibrarianScreen.module.css'

/** What each method does, and how it did in the experiment's main run. */
const METHOD_TEXT: Record<LibrarianMethod, string> = {
  'bm25+dense': 'words and meaning together; the best in the experiment (recall@10 0.860).',
  bm25: 'words only; needs no model, so it also works while the model is not loaded (0.843).',
  dense: 'meaning only, with the embedding model (0.747).',
  'dense+descriptors':
    'meaning, plus the LLM’s short descriptions of the question and the passage (0.718). Only the experiment’s books have descriptions; the others are found by meaning only. Each question waits for the LLM.',
}

/**
 * `/admin/librarian` — turn the librarian on, give it an LLM, choose how many passages a reply
 * shows, and watch the library being indexed.
 */
export function AdminLibrarianScreen() {
  const settings = useInstanceSettings()
  const progress = useLibrarianProgress()
  const update = useUpdateSettings()
  const retry = useRetryLibrarian()
  // Drafts start empty (null) and show the stored value until the admin types. A save clears
  // them, so the field shows what the server stored, not what was typed.
  const [model, setModel] = useState<string | null>(null)
  const [passages, setPassages] = useState<string | null>(null)
  const [key, setKey] = useState('')
  const [outcome, setOutcome] = useState<Outcome | null>(null)

  function save(
    section: SectionName,
    patch: InstanceSettingsPatch,
    said: string,
    after?: () => void
  ) {
    update.mutate(patch, {
      onSuccess: () => {
        setOutcome({ section, ok: true, said })
        after?.()
      },
      onError: (err) => setOutcome({ section, ok: false, said: messageFor(err) }),
    })
  }

  if (settings.isPending || progress.isPending) {
    return (
      <SkeletonDelay>
        <SkeletonRows rows={4} height="52px" />
      </SkeletonDelay>
    )
  }
  if (settings.isError || progress.isError) {
    const error = settings.error ?? progress.error
    return (
      <ErrorBlock
        message={messageFor(error)}
        onRetry={() => {
          void settings.refetch()
          void progress.refetch()
        }}
      />
    )
  }

  const current = settings.data
  const status = progress.data

  return (
    <>
      <Section
        title="Librarian"
        hint="The librarian answers a reader's question with the passages search finds in the library. It works, and indexes new books, only while it is on and an LLM API key is set."
      >
        <p className={styles.line} role="status">
          {adminStateText(status)}
        </p>
        <div className={styles.actionRow}>
          <label>
            <input
              type="checkbox"
              checked={current.librarian_enabled}
              disabled={update.isPending}
              onChange={(event) =>
                save(
                  'enabled',
                  { librarian_enabled: event.target.checked },
                  event.target.checked ? 'Turned on.' : 'Turned off.'
                )
              }
            />{' '}
            The librarian is on
          </label>
          <Said section="enabled" outcome={outcome} />
        </div>
      </Section>

      <Section
        title="LLM"
        hint="The model the librarian will write answers with. Search does not call it yet, but the librarian starts only once a key is set."
      >
        <form
          onSubmit={(event: FormEvent) => {
            event.preventDefault()
            if (model === null) return
            save('model', { llm_model: model.trim() }, 'Model saved.', () => setModel(null))
          }}
        >
          <label className={styles.label} htmlFor="llm-model">
            Model
          </label>
          <div className={styles.actionRow}>
            <input
              id="llm-model"
              className={styles.input}
              value={model ?? current.llm_model}
              onChange={(event) => setModel(event.target.value)}
            />
            <button type="submit" className={styles.action} disabled={model === null}>
              Save model
            </button>
            <Said section="model" outcome={outcome} />
          </div>
        </form>

        <form
          onSubmit={(event: FormEvent) => {
            event.preventDefault()
            if (!key.trim()) return
            save('key', { llm_api_key: key.trim() }, 'Key saved.', () => setKey(''))
          }}
        >
          <label className={styles.label} htmlFor="llm-api-key">
            API key
          </label>
          <p className={styles.line}>
            {current.llm_api_key_set
              ? 'A key is set. It is never shown again; type a new one to replace it.'
              : 'No key is set.'}
          </p>
          <div className={styles.actionRow}>
            <input
              id="llm-api-key"
              type="password"
              autoComplete="off"
              className={styles.input}
              value={key}
              onChange={(event) => setKey(event.target.value)}
            />
            <button type="submit" className={styles.action} disabled={!key.trim()}>
              Save key
            </button>
            {current.llm_api_key_set && (
              <button
                type="button"
                className={styles.action}
                onClick={() => save('key', { llm_api_key: null }, 'Key removed.')}
              >
                Remove key
              </button>
            )}
            <Said section="key" outcome={outcome} />
          </div>
          <p className={styles.hint}>
            The key is stored in the database without encryption, so a backup of the database holds
            it. Keep backups as safe as the key.
          </p>
        </form>
      </Section>

      <Section
        title="Passages per reply"
        hint={`How many passages the librarian quotes in one reply, best first: 1 to ${MAX_PASSAGES}.`}
      >
        <form
          onSubmit={(event: FormEvent) => {
            event.preventDefault()
            if (passages === null) return
            save('passages', { librarian_passages: Number(passages) }, 'Saved.', () =>
              setPassages(null)
            )
          }}
        >
          <label className={styles.label} htmlFor="librarian-passages">
            Passages
          </label>
          <div className={styles.actionRow}>
            <input
              id="librarian-passages"
              type="number"
              min={1}
              max={MAX_PASSAGES}
              className={styles.number}
              value={passages ?? String(current.librarian_passages)}
              onChange={(event) => setPassages(event.target.value)}
            />
            <button type="submit" className={styles.action} disabled={passages === null}>
              Save
            </button>
            <Said section="passages" outcome={outcome} />
          </div>
        </form>
      </Section>

      <Section
        title="Search method"
        hint="How the librarian finds passages. Recall@10 is the share of the experiment's 415 questions (main run, 27 November) whose passage was in the first 10."
      >
        <fieldset className={styles.methods}>
          <legend className={styles.label}>Method</legend>
          {status.methods.map((method) => (
            <label key={method} className={styles.method}>
              <input
                type="radio"
                name="librarian-method"
                value={method}
                checked={current.librarian_method === method}
                disabled={update.isPending}
                onChange={() =>
                  save('method', { librarian_method: method }, `Now searching with ${method}.`)
                }
              />{' '}
              <strong>{method}</strong> — {METHOD_TEXT[method]}
            </label>
          ))}
        </fieldset>
        <Said section="method" outcome={outcome} />
      </Section>

      <Indexing
        status={status}
        retrying={retry.isPending}
        onRetry={() =>
          retry.mutate(undefined, {
            onSuccess: () => setOutcome({ section: 'retry', ok: true, said: 'Trying again.' }),
            onError: (err) => setOutcome({ section: 'retry', ok: false, said: messageFor(err) }),
          })
        }
        outcome={outcome}
      />
    </>
  )
}

function Indexing({
  status,
  retrying,
  onRetry,
  outcome,
}: {
  status: LibrarianProgress
  retrying: boolean
  onRetry: () => void
  outcome: Outcome | null
}) {
  const canRetry = status.state === 'model_failed' || status.failures.length > 0
  return (
    <Section
      title="Indexing"
      hint="Each book is split into passages and stored for search, one book at a time, in the background."
    >
      <dl className={styles.counts}>
        <Count label="Books" value={status.books} />
        <Count label="Indexed" value={status.indexed} />
        <Count label="Waiting" value={status.pending} />
        <Count label="Failed" value={status.failed} />
      </dl>
      {status.current_book && <p className={styles.line}>Now indexing: {status.current_book}</p>}
      {status.model_error && (
        <p className={styles.error}>
          <Icon name="x" size={14} />
          {status.model_error}
        </p>
      )}
      {status.failures.length > 0 && (
        <ul className={styles.list} aria-label="Books that could not be indexed">
          {status.failures.map((failure) => (
            <li key={failure.book_id} className={styles.row}>
              <Link className={styles.name} to={bookPath(failure.book_id)}>
                {failure.title}
              </Link>
              <span className={styles.detail}>{failure.reason}</span>
            </li>
          ))}
        </ul>
      )}
      {canRetry && (
        <div className={styles.actionRow}>
          <button type="button" className={styles.action} disabled={retrying} onClick={onRetry}>
            Try again
          </button>
          <Said section="retry" outcome={outcome} />
        </div>
      )}
    </Section>
  )
}

type SectionName = 'enabled' | 'model' | 'key' | 'passages' | 'method' | 'retry'

interface Outcome {
  section: SectionName
  ok: boolean
  said: string
}

/** What the last save did, beside the control that did it. */
function Said({ section, outcome }: { section: SectionName; outcome: Outcome | null }) {
  if (!outcome || outcome.section !== section) return null
  return (
    <p className={outcome.ok ? styles.succeeded : styles.error} role="status">
      <Icon name={outcome.ok ? 'check' : 'x'} size={14} />
      {outcome.said}
    </p>
  )
}

function Count({ label, value }: { label: string; value: number }) {
  return (
    <div className={styles.count}>
      <dt className={styles.countLabel}>{label}</dt>
      <dd className={styles.countValue}>{value}</dd>
    </div>
  )
}

function Section({
  title,
  hint,
  children,
}: {
  title: string
  hint: string
  children: React.ReactNode
}) {
  return (
    <section className={styles.section}>
      <h2 className={styles.sectionTitle}>{title}</h2>
      <p className={styles.hint}>{hint}</p>
      {children}
    </section>
  )
}
