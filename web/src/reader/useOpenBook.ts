import { useCallback, useEffect, useState, type RefObject } from 'react'

import { useBook } from '../book/useBook'
import { ReaderError, type OpenBook } from './BookReader'
import { useBookReader } from './BookReaderContext'

/** The book drawn into `host`, or why it could not be. */
export interface OpenState {
  /** Null until the book is open. */
  open: OpenBook | null
  failure: ReaderError | null
  /** Opens the book again, after a failure worth retrying. */
  retry(): void
}

/**
 * Opens the book into `host` once its record has loaded, and releases it on the way out.
 *
 * @param host The element the book is drawn into. It must be on screen while the book opens.
 */
export function useOpenBook(bookId: number, host: RefObject<HTMLElement | null>): OpenState {
  const reader = useBookReader()
  const loaded = useBook(bookId).isSuccess
  const [open, setOpen] = useState<OpenBook | null>(null)
  const [failure, setFailure] = useState<ReaderError | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const mount = host.current
    if (!mount || !loaded) return
    let cancelled = false

    reader
      .open(bookId, mount)
      .then((opened) => {
        if (!cancelled) setOpen(opened)
      })
      .catch((error: unknown) => {
        if (cancelled) return
        setFailure(
          error instanceof ReaderError
            ? error
            : new ReaderError('parse', 'This book could not be opened.')
        )
      })

    return () => {
      cancelled = true
      reader.destroy()
    }
  }, [reader, bookId, attempt, loaded, host])

  const retry = useCallback(() => {
    setFailure(null)
    setAttempt((n) => n + 1)
  }, [])

  return { open, failure, retry }
}
