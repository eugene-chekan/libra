import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'

import { useApi } from '../api/ApiProvider'
import { ApiError, messageFor } from '../api/errors'
import type { Book } from '../api/types'
import { queryKeys } from '../queryKeys'
import { useUploadBook } from './useUploadBook'

/** What happened to one file of a batch. */
export type BatchRow =
  | { file: File; status: 'waiting' | 'adding' }
  | { file: File; status: 'added'; book: Book; shelfError: string | null }
  | { file: File; status: 'duplicate'; bookId: number }
  | { file: File; status: 'failed'; message: string }

export interface BatchUpload {
  rows: BatchRow[]
  shelfId: number | null
  /** Puts every book this batch added, and every one it adds later, on `shelfId`. */
  chooseShelf: (shelfId: number | null) => void
}

/** Uploads `files` one at a time, in order, and reports each file's row. */
export function useBatchUpload(files: File[]): BatchUpload {
  const api = useApi()
  const queryClient = useQueryClient()
  const upload = useUploadBook()
  const [rows, setRows] = useState<BatchRow[]>(() =>
    files.map((file) => ({ file, status: 'waiting' }))
  )
  const [shelfId, setShelfId] = useState<number | null>(null)
  // Read when a shelf write is sent, so the newest choice always wins.
  const shelf = useRef<number | null>(null)

  function setRow(index: number, row: BatchRow) {
    setRows((current) => current.map((old, i) => (i === index ? row : old)))
  }

  // The books this batch added, by row. A ref, so a shelf chosen between an
  // upload's answer and the next render still finds the book.
  const added = useRef(new Map<number, Book>())
  // One chain of shelf writes per book: a later write never overtakes an earlier one.
  const writes = useRef(new Map<number, Promise<void>>())

  function placeOnShelf(index: number, book: Book): Promise<void> {
    const previous = writes.current.get(book.id) ?? Promise.resolve()
    const next = previous.then(async () => {
      let shelfError: string | null = null
      try {
        await api.setBookState(book.id, { shelf_id: shelf.current })
      } catch (caught) {
        shelfError = messageFor(caught)
      }
      setRows((current) =>
        current.map((row, i) =>
          i === index && row.status === 'added' ? { ...row, shelfError } : row
        )
      )
      void queryClient.invalidateQueries({ queryKey: queryKeys.book(book.id) })
      void queryClient.invalidateQueries({ queryKey: queryKeys.books })
      void queryClient.invalidateQueries({ queryKey: queryKeys.shelves })
    })
    writes.current.set(book.id, next)
    return next
  }

  function chooseShelf(target: number | null) {
    shelf.current = target
    setShelfId(target)
    for (const [index, book] of added.current) void placeOnShelf(index, book)
  }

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

    async function run() {
      for (const [index, file] of files.entries()) {
        if (!open.current) return
        setRow(index, { file, status: 'adding' })
        try {
          const book = await upload.mutateAsync(file)
          added.current.set(index, book)
          setRow(index, { file, status: 'added', book, shelfError: null })
          if (shelf.current !== null) await placeOnShelf(index, book)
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

  return { rows, shelfId, chooseShelf }
}
