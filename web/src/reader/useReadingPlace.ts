import { useCallback, useEffect, useRef, useState } from 'react'

import { useBook, useWriteProgress } from '../book/useBook'
import type { OpenBook, ReaderPosition } from './BookReader'
import { useBookReader } from './BookReaderContext'

/** How long after the last page turn the new place is worth a request. */
export const WRITE_AFTER_MS = 1000

const NOWHERE: ReaderPosition = {
  mark: null,
  index: 0,
  progress: null,
  pages: null,
  atStart: true,
  atEnd: false,
}

/** Where the reader is, and every way of moving that the screen offers. */
export interface ReadingPlace {
  position: ReaderPosition
  /** The place a link left, while the reader is still away from it. */
  returnTo: ReaderPosition | null
  next(): void
  previous(): void
  goToChapter(index: number): void
  /** Back to the page the link left. */
  goBack(): void
  /** Closes the way back, keeping the page on screen as the reading place. */
  stayHere(): void
}

/**
 * Goes back to the saved place when a book opens, and saves the place a second after each move.
 *
 * Opening a book is not a move, so a resume never overwrites the place it restores. Neither is a
 * page turned while a link has taken the reader away, so the book still opens where they left.
 * Opening at a chapter counts as such a link: the saved place stays, as the way back.
 *
 * @param open The book once it is open, or null before. A new value is a new open: it resumes.
 * @param chapter A spine index to open at instead of the saved place, or null.
 */
export function useReadingPlace(
  bookId: number,
  open: OpenBook | null,
  chapter: number | null = null
): ReadingPlace {
  const reader = useBookReader()
  const book = useBook(bookId)
  const { mutate: writeProgress } = useWriteProgress(bookId)
  const [position, setPosition] = useState<ReaderPosition>(NOWHERE)
  const [returnTo, setReturnTo] = useState<ReaderPosition | null>(null)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const resumed = useRef<OpenBook | null>(null)

  const savedMark = book.data?.position ?? null
  const savedProgress = book.data?.progress ?? 0

  // An address goes back exactly. A percentage is best effort, and only for a book stored
  // before addresses were kept.
  useEffect(() => {
    if (!open || resumed.current === open) return
    resumed.current = open
    if (chapter !== null) {
      void reader.goToChapter(chapter).then(() => {
        if (savedMark !== null)
          setReturnTo({ ...NOWHERE, mark: savedMark, progress: savedProgress })
      })
    } else if (savedMark !== null) void reader.goTo(savedMark)
    else if (savedProgress > 0) void reader.goToProgress(savedProgress)
  }, [open, chapter, savedMark, savedProgress, reader])

  useEffect(() => {
    if (!open) return
    return reader.onMove(setPosition)
  }, [open, reader])

  useEffect(
    () => () => {
      if (timer.current !== null) clearTimeout(timer.current)
    },
    []
  )

  /** Stores one place. The last page finishes the book, which stamps `finished_at`. */
  const write = useCallback(
    (at: ReaderPosition) =>
      writeProgress({ progress: at.atEnd ? 1 : at.progress, position: at.mark }),
    [writeProgress]
  )

  const save = useCallback(() => {
    if (timer.current !== null) clearTimeout(timer.current)
    timer.current = setTimeout(() => {
      timer.current = null
      write(reader.position())
    }, WRITE_AFTER_MS)
  }, [reader, write])

  // A second link keeps the first way back, so a note that links on still returns to the page
  // the reading was on. A save still waiting from a turn just before the link was meant for the
  // page the link leaves, so that page is written now.
  useEffect(() => {
    if (!open) return
    return reader.onLinkFollowed((from) => {
      if (timer.current !== null) {
        clearTimeout(timer.current)
        timer.current = null
        write(from)
      }
      setReturnTo((kept) => kept ?? from)
    })
  }, [open, reader, write])

  const moveAndSave = useCallback(
    (move: () => Promise<void>) => {
      void move().then(save)
    },
    [save]
  )

  const turn = useCallback(
    (move: () => Promise<void>) => {
      if (returnTo === null) moveAndSave(move)
      else void move()
    },
    [moveAndSave, returnTo]
  )

  const next = useCallback(() => turn(() => reader.next()), [turn, reader])
  const previous = useCallback(() => turn(() => reader.previous()), [turn, reader])

  const goToChapter = useCallback(
    (index: number) => {
      setReturnTo(null)
      moveAndSave(() => reader.goToChapter(index))
    },
    [moveAndSave, reader]
  )

  const goBack = useCallback(() => {
    const mark = returnTo?.mark
    setReturnTo(null)
    if (mark) moveAndSave(() => reader.goTo(mark))
  }, [moveAndSave, reader, returnTo])

  const stayHere = useCallback(() => {
    setReturnTo(null)
    save()
  }, [save])

  return { position, returnTo, next, previous, goToChapter, goBack, stayHere }
}
