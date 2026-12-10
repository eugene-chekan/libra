import { useEffect, useRef, useState } from 'react'

import { ApiError, messageFor } from '../api/errors'
import type { Book } from '../api/types'
import { useUploadBook } from './useUploadBook'

/** What happened to one file of a batch. */
export type BatchRow =
  | { file: File; status: 'waiting' | 'adding' }
  | { file: File; status: 'added'; book: Book; shelfError: string | null }
  | { file: File; status: 'duplicate'; bookId: number }
  | { file: File; status: 'failed'; message: string }

/** Uploads `files` one at a time, in order, and reports each file's row. */
export function useBatchUpload(files: File[], shelfId: number | null): BatchRow[] {
  const upload = useUploadBook()
  const [rows, setRows] = useState<BatchRow[]>(() =>
    files.map((file) => ({ file, status: 'waiting' }))
  )
  void shelfId

  // Cleared only by a real unmount: StrictMode runs effects twice, and a
  // cleanup flag would stop the batch after its first file.
  const open = useRef(true)
  useEffect(() => {
    open.current = true
    return () => {
      open.current = false
    }
  }, [])

  const started = useRef(false)
  useEffect(() => {
    if (started.current) return
    started.current = true
    const setRow = (index: number, row: BatchRow) =>
      setRows((current) => current.map((old, i) => (i === index ? row : old)))

    async function run() {
      for (const [index, file] of files.entries()) {
        if (!open.current) return
        setRow(index, { file, status: 'adding' })
        try {
          const book = await upload.mutateAsync(file)
          setRow(index, { file, status: 'added', book, shelfError: null })
        } catch (caught) {
          setRow(
            index,
            caught instanceof ApiError && caught.status === 409 && caught.bookId !== null
              ? { file, status: 'duplicate', bookId: caught.bookId }
              : { file, status: 'failed', message: messageFor(caught) }
          )
        }
      }
    }

    void run()
    // The batch runs once, for the files the window opened with.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return rows
}
