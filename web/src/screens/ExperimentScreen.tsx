import { useState } from 'react'
import { Link } from 'react-router-dom'

import { messageFor } from '../api/errors'
import {
  EXPERIMENT_METHODS,
  type ExperimentOverview,
  type ExperimentProtocol,
  type ExperimentTest,
} from '../api/types'
import { CurveChart, RecallChart } from '../experiment/Charts'
import { ExperimentSearch } from '../experiment/ExperimentSearch'
import { METHOD_COLOURS, METHOD_TEXT, pValue, points, share } from '../experiment/methods'
import { useExperiment } from '../experiment/useExperiment'
import { bookPath } from '../routes'
import shell from '../shell/AppShell.module.css'
import { ErrorBlock } from '../widgets/ErrorBlock'
import { SkeletonDelay, SkeletonRows } from '../widgets/Skeleton'
import styles from '../experiment/Experiment.module.css'

const SETS = [
  { value: 'all', label: 'All questions' },
  { value: 'hand', label: 'Hand-written' },
  { value: 'drafted', label: 'LLM-drafted, reviewed' },
] as const

type QuestionSet = (typeof SETS)[number]['value']

/** `/experiment` — the diploma's retrieval experiment: design, settings, results, live search. */
export function ExperimentScreen() {
  const overview = useExperiment()

  if (overview.isPending) {
    return (
      <SkeletonDelay>
        <SkeletonRows rows={6} height="52px" />
      </SkeletonDelay>
    )
  }
  if (overview.isError) {
    return (
      <ErrorBlock message={messageFor(overview.error)} onRetry={() => void overview.refetch()} />
    )
  }
  const data = overview.data

  return (
    <>
      <h1 className={shell.pageTitle}>Experiment</h1>
      <p className={styles.lead}>
        Which way of searching finds the passage of a book that answers a reader’s question? This
        page shows the diploma’s experiment: how it was set up, what it found, and its six search
        methods working on the same 40 books.
      </p>
      <nav className={styles.toc} aria-label="On this page">
        <a href="#design">Design</a>
        <a href="#settings">Settings</a>
        <a href="#results">Results</a>
        <a href="#search">Try the search</a>
        <a href="#books">Books</a>
      </nav>
      {!data.available && (
        <p className={styles.problem} role="status">
          The experiment’s saved results cannot be read: {data.problem}
        </p>
      )}
      <Design data={data} />
      {data.protocol && <Settings protocol={data.protocol} />}
      {data.available && <Results data={data} />}
      {data.available && (
        <Section id="search" title="Try the search">
          <p className={styles.hint}>
            Each method searches only the experiment’s books, ranks every passage as the run did,
            and shows its first few. A run question shows where each method put its source passage
            now and in the run; the two can differ a little when the books were indexed in another
            order.
          </p>
          <ExperimentSearch overview={data} />
        </Section>
      )}
      {data.available && <Books data={data} />}
    </>
  )
}

function Section({
  id,
  title,
  children,
}: {
  id: string
  title: string
  children: React.ReactNode
}) {
  return (
    <section id={id} className={styles.section} aria-labelledby={`${id}-title`}>
      <h2 id={`${id}-title`} className={styles.sectionTitle}>
        {title}
      </h2>
      {children}
    </section>
  )
}

function Count({ label, value }: { label: string; value: string | number }) {
  return (
    <div className={styles.count}>
      <dt className={styles.countLabel}>{label}</dt>
      <dd className={styles.countValue}>{value}</dd>
    </div>
  )
}

function questionCount(data: ExperimentOverview, set: string): number | undefined {
  return data.summary.find((row) => row.set === set && row.genre === 'all')?.questions
}

function Design({ data }: { data: ExperimentOverview }) {
  const fiction = data.books.filter((book) => book.genre === 'fiction').length
  return (
    <Section id="design" title="Design">
      <p className={styles.text}>
        Each book is cut into passages of about 250 words, never more than 450 tokens. A question
        was written on one passage, its <em>source</em>. Each method ranks every passage of the 40
        books for the question. A method finds the question at <em>k</em> when the source is among
        its first k passages.
      </p>
      <p className={styles.text}>
        The diploma’s hypothesis is that descriptors help. <strong>H1</strong>: meaning search with
        descriptors (dense+descriptors) finds more sources than meaning alone (dense).{' '}
        <strong>H2</strong>: it also finds more than words and meaning together (bm25+dense), so the
        gain comes from the descriptors and not from merging two lists. Both are tested in each
        genre.
      </p>
      {data.available && (
        <dl className={styles.counts}>
          <Count label="Books" value={data.books.length} />
          <Count label="Fiction" value={fiction} />
          <Count label="Non-fiction" value={data.books.length - fiction} />
          <Count label="Questions" value={questionCount(data, 'all') ?? '—'} />
          <Count label="Hand-written" value={questionCount(data, 'hand') ?? '—'} />
          <Count label="LLM-drafted" value={questionCount(data, 'drafted') ?? '—'} />
        </dl>
      )}
      <h3 className={styles.subTitle}>The six methods</h3>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">Method</th>
            <th scope="col">How it ranks passages</th>
          </tr>
        </thead>
        <tbody>
          {EXPERIMENT_METHODS.map((method) => (
            <tr key={method}>
              <th scope="row" className={styles.methodCell}>
                <span
                  className={styles.swatch}
                  style={{ background: METHOD_COLOURS[method] }}
                  aria-hidden="true"
                />
                {method}
              </th>
              <td>{METHOD_TEXT[method]}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h3 className={styles.subTitle}>The measures</h3>
      <ul className={styles.textList}>
        <li>
          <strong>recall@k</strong>: the share of questions whose source is in a method’s first k
          passages. recall@10 is the main measure.
        </li>
        <li>
          <strong>MRR@10</strong>: the mean of 1 / rank of the source, counting 0 when it is past
          rank 10. It rewards finding the source early.
        </li>
        <li>
          <strong>Interval</strong>: a 95% bootstrap interval. <strong>p</strong>: a randomisation
          test; <strong>p (Holm)</strong> is corrected for testing five hypotheses at once.
        </li>
      </ul>
    </Section>
  )
}

function Settings({ protocol }: { protocol: ExperimentProtocol }) {
  const items: [string, string | number][] = [
    ['Protocol', protocol.protocol],
    ['Run', `${protocol.run} (commit ${protocol.git_commit.slice(0, 7)})`],
    ['Chunker version', protocol.chunker_version],
    ['Embedding model', protocol.embedding_model],
    ['Descriptor LLM', protocol.descriptor_model],
    ['Descriptor prompt', protocol.prompt_version],
    ['Descriptors per passage', protocol.chunk_descriptors],
    ['Descriptors per question', protocol.question_descriptors],
    ['Passages ranked by each method', protocol.depth],
    ['RRF constant k', protocol.rrf_k],
    ['Measures', `recall@${protocol.k_values.join(', recall@')}, MRR@${protocol.mrr_k}`],
    ['Bootstrap resamples', protocol.resamples.toLocaleString('en')],
    ['Confidence', `${protocol.confidence * 100}%`],
    ['Significance level', protocol.alpha],
    ['Random seed', protocol.seed],
  ]
  return (
    <Section id="settings" title="Settings">
      <p className={styles.hint}>
        Fixed before the full run, in protocol {protocol.protocol}. Search on this page uses the
        same values.
      </p>
      <dl className={styles.settings}>
        {items.map(([name, value]) => (
          <div key={name} className={styles.setting}>
            <dt>{name}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      <details className={styles.details}>
        <summary>The prompt for a passage’s descriptors</summary>
        <pre className={styles.prompt}>{protocol.chunk_prompt}</pre>
      </details>
      <details className={styles.details}>
        <summary>The prompt for a question’s descriptors</summary>
        <pre className={styles.prompt}>{protocol.question_prompt}</pre>
      </details>
    </Section>
  )
}

/** A test's result in words: better, worse, or no clear difference. */
export function verdict(test: ExperimentTest, alpha: number): string {
  const p = test.p_holm ?? test.p
  if (p >= alpha) return 'No significant difference'
  return test.difference > 0 ? 'Significantly better' : 'Significantly worse'
}

function Results({ data }: { data: ExperimentOverview }) {
  const [set, setSet] = useState<QuestionSet>('all')
  const alpha = data.protocol?.alpha ?? 0.05
  const overall = data.summary.filter((row) => row.set === 'all' && row.genre === 'all')
  const best = [...overall].sort((a, b) => b.recall_10 - a.recall_10)[0]
  const tested = overall.find((row) => row.method === 'dense+descriptors')
  const rows = data.summary.filter((row) => row.set === set)

  return (
    <Section id="results" title="Results">
      <ul className={styles.findings}>
        {best && (
          <li>
            The best method is <strong>{best.method}</strong>: it finds{' '}
            {Math.round(best.recall_10 * 100)}% of the sources in its first 10 passages.
          </li>
        )}
        {tested && (
          <li>
            dense+descriptors finds {Math.round(tested.recall_10 * 100)}% of the sources in its
            first 10.
          </li>
        )}
        {data.tests
          .filter((test) => test.family === 'main')
          .map((test) => (
            <li key={test.name}>
              <strong>{test.name}</strong> ({test.comparison}): {verdict(test, alpha).toLowerCase()}
              , {points(test.difference)} points.
            </li>
          ))}
      </ul>

      <h3 className={styles.subTitle}>recall@10 by genre</h3>
      <p className={styles.hint}>
        All {questionCount(data, 'all')} questions. Each whisker is the 95% interval.
      </p>
      <RecallChart rows={data.recall} />

      <div className={styles.filters} role="radiogroup" aria-label="Questions">
        {SETS.map(({ value, label }) => (
          <label key={value} className={set === value ? styles.filterOn : styles.filter}>
            <input
              type="radio"
              name="question-set"
              className={styles.visuallyHidden}
              checked={set === value}
              onChange={() => setSet(value)}
            />
            {label}
          </label>
        ))}
      </div>

      <h3 className={styles.subTitle}>
        recall@k: how many sources each method finds in its first k
      </h3>
      <CurveChart curves={data.curves.filter((curve) => curve.set === set)} />

      <h3 className={styles.subTitle}>Every score</h3>
      <div className={styles.tableScroll}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Method</th>
              <th scope="col">Genre</th>
              <th scope="col" className={styles.number}>
                Questions
              </th>
              <th scope="col" className={styles.number}>
                recall@5
              </th>
              <th scope="col" className={styles.number}>
                recall@10
              </th>
              <th scope="col" className={styles.number}>
                MRR@10
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.method}-${row.genre}`}>
                <th scope="row" className={styles.methodCell}>
                  {row.method}
                </th>
                <td>{row.genre}</td>
                <td className={styles.number}>{row.questions}</td>
                <td className={styles.number}>{share(row.recall_5)}</td>
                <td className={styles.number}>{share(row.recall_10)}</td>
                <td className={styles.number}>{share(row.mrr_10)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h3 className={styles.subTitle}>The hypotheses</h3>
      <p className={styles.hint}>
        Differences in recall@10, in percentage points. H1, H2 and H3 form the main family,
        corrected by Holm’s method; H4 is a secondary question and is not corrected.
      </p>
      <div className={styles.tableScroll}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Test</th>
              <th scope="col">Comparison</th>
              <th scope="col" className={styles.number}>
                Difference
              </th>
              <th scope="col" className={styles.number}>
                95% interval
              </th>
              <th scope="col" className={styles.number}>
                p
              </th>
              <th scope="col" className={styles.number}>
                p (Holm)
              </th>
              <th scope="col">Result</th>
            </tr>
          </thead>
          <tbody>
            {data.tests.map((test) => (
              <tr key={test.name}>
                <th scope="row">{test.name}</th>
                <td>{test.comparison}</td>
                <td className={styles.number}>{points(test.difference)}</td>
                <td className={styles.number}>
                  {points(test.low)} to {points(test.high)}
                </td>
                <td className={styles.number}>{pValue(test.p)}</td>
                <td className={styles.number}>
                  {test.p_holm === null ? '—' : pValue(test.p_holm)}
                </td>
                <td>{verdict(test, alpha)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Section>
  )
}

function Books({ data }: { data: ExperimentOverview }) {
  return (
    <Section id="books" title="Books">
      <p className={styles.hint}>
        The 40 test books, all public domain, from Standard Ebooks. A book counts as in this library
        when a file with the same SHA-256 was uploaded.
      </p>
      <div className={styles.tableScroll}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Title</th>
              <th scope="col">Author</th>
              <th scope="col">Genre</th>
              <th scope="col">In this library</th>
              <th scope="col">Indexed</th>
              <th scope="col">Descriptors</th>
            </tr>
          </thead>
          <tbody>
            {data.books.map((book) => (
              <tr key={book.file}>
                <th scope="row">
                  {book.book_id === null ? (
                    book.title
                  ) : (
                    <Link to={bookPath(book.book_id)}>{book.title}</Link>
                  )}
                </th>
                <td>{book.author}</td>
                <td>{book.genre}</td>
                <td>{book.book_id === null ? 'No' : 'Yes'}</td>
                <td>{book.indexed ? 'Yes' : 'No'}</td>
                <td>{book.descriptors ? 'Yes' : 'No'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Section>
  )
}
