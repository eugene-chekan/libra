import { Link } from 'react-router-dom'

import type { Citation, LibrarianMessage } from '../api/types'
import { bookPath, readerPath } from '../routes'
import { Icon } from '../widgets/Icon'
import { useLibrarian } from './LibrarianProvider'
import styles from './MessageBubble.module.css'

/** A reply's passages, best first; a reply stored before the list holds one `citation`. */
export function citationsOf(meta: LibrarianMessage['meta']): Citation[] {
  return meta.citations ?? (meta.citation ? [meta.citation] : [])
}

/** One turn in the conversation: the reader's own, or the librarian's. */
export function MessageBubble({ message }: { message: LibrarianMessage }) {
  const { close } = useLibrarian()

  if (message.role === 'user') {
    return <div className={styles.reader}>{message.content}</div>
  }

  return (
    <div className={styles.librarian}>
      {message.meta.tool_call && (
        <div className={styles.toolStatus}>{message.meta.tool_call.summary}</div>
      )}
      <div className={styles.label}>Librarian</div>
      <div className={styles.body}>{message.content}</div>
      {citationsOf(message.meta).map((citation, index) => (
        <figure key={index} className={styles.passage}>
          {citation.excerpt && (
            <blockquote className={styles.excerpt}>{citation.excerpt}</blockquote>
          )}
          <figcaption>
            <Link
              to={bookPath(citation.book_id)}
              className={styles.citation}
              aria-label={`Cited book: ${citation.title}`}
            >
              <Icon name="book-open" size={12} />
              {citation.title}
            </Link>
            {citation.spine_index !== undefined ? (
              <Link
                to={readerPath(citation.book_id, citation.spine_index)}
                className={styles.chapter}
                aria-label={`${citation.chapter_title ?? 'Open'} in the reader`}
                // The reader fills the window, so the panel would cover the book.
                onClick={close}
              >
                {citation.chapter_title ?? 'Open in the reader'}
              </Link>
            ) : (
              citation.chapter_title && (
                <span className={styles.chapter}>{citation.chapter_title}</span>
              )
            )}
          </figcaption>
        </figure>
      ))}
    </div>
  )
}

/** The reply still streaming in: a live tool-call status and a growing caret-terminated body. */
export function StreamingBubble({
  toolStatusLabel,
  text,
}: {
  toolStatusLabel: string | null
  text: string
}) {
  return (
    <div className={styles.librarian}>
      {toolStatusLabel && (
        <div className={styles.toolStatus}>
          <Icon name="search" size={14} />
          {toolStatusLabel}
        </div>
      )}
      <div className={styles.label}>Librarian</div>
      <div className={styles.body}>
        {text}
        <span className={styles.caret} />
      </div>
    </div>
  )
}
