import { useEffect, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'

import { bookLoadFailure, MISSING_BOOK, useBook } from '../book/useBook'
import { bookPath, READER_CHAPTER, routes } from '../routes'
import { useLibrarian } from '../librarian/LibrarianProvider'
import { ErrorBlock } from '../widgets/ErrorBlock'
import { AppearanceMenu } from './AppearanceMenu'
import { loadAppearance, saveAppearance } from './appearance'
import type { Appearance } from './BookReader'
import { useIsPhone } from '../shell/useIsPhone'
import { useBookReader } from './BookReaderContext'
import { chapterAt } from './chapterAt'
import { ContentsDrawer } from './ContentsDrawer'
import { PageArrows } from './PageArrows'
import { ReaderBar } from './ReaderBar'
import styles from './ReaderScreen.module.css'
import { ReturnToPlace } from './ReturnToPlace'
import { useOpenBook } from './useOpenBook'
import { usePageKeys } from './usePageKeys'
import { useReadingPlace } from './useReadingPlace'

/** How much of each edge turns a page. A third either side, leaving the middle alone. */
const TAP_ZONE = 1 / 3

/** A spine index from the path, or null when it is missing or not a whole number from zero. */
function chapterFrom(value: string | null): number | null {
  return value !== null && /^\d+$/.test(value) ? Number(value) : null
}

/** `/books/:id/read` — the whole window, with no application furniture. */
export function ReaderScreen() {
  const { id } = useParams()
  const bookId = Number(id)
  const [search] = useSearchParams()
  const librarian = useLibrarian()

  // The reader fills the window and has no way to the panel, so a passage that opens it closes it.
  useEffect(() => {
    if (librarian.isOpen) librarian.close()
  }, [librarian])

  if (!Number.isInteger(bookId)) {
    return (
      <div className={styles.screen}>
        <div className={styles.overlay}>
          <div className={styles.overlayColumn}>
            <ErrorBlock message={MISSING_BOOK} action={<BackToLibrary />} />
          </div>
        </div>
      </div>
    )
  }

  return <BookOnScreen bookId={bookId} chapter={chapterFrom(search.get(READER_CHAPTER))} />
}

function BookOnScreen({ bookId, chapter }: { bookId: number; chapter: number | null }) {
  const reader = useBookReader()
  const isPhone = useIsPhone()
  const book = useBook(bookId)
  const host = useRef<HTMLDivElement>(null)
  const { open, failure, retry } = useOpenBook(bookId, host)
  const place = useReadingPlace(bookId, open, chapter)
  const { position, returnTo, next: goNext, previous: goPrevious } = place

  const [panel, setPanel] = useState<'contents' | 'appearance' | null>(null)
  const [appearance, setAppearance] = useState<Appearance>(loadAppearance)

  useEffect(() => {
    if (open) reader.setAppearance(appearance)
  }, [reader, open, appearance])

  usePageKeys(goPrevious, goNext, open !== null && panel === null)

  // Tap the outer thirds to turn a page. Phone only: a mouse has the arrows and the keyboard,
  // and clicking the text to turn there would be a surprise rather than a shortcut. The middle
  // third is left alone because that is where a thumb rests and where a menu is dismissed.
  useEffect(() => {
    if (!isPhone || !open || panel !== null) return
    return reader.onTap((fraction) => {
      if (fraction < TAP_ZONE) goPrevious()
      else if (fraction > 1 - TAP_ZONE) goNext()
    })
  }, [isPhone, open, panel, reader, goPrevious, goNext])

  const title = open?.title ?? book.data?.title ?? 'Book'

  function chooseChapter(index: number) {
    place.goToChapter(index)
    setPanel(null)
  }

  function chooseAppearance(next: Appearance) {
    setAppearance(next)
    saveAppearance(next)
  }

  return (
    <div className={styles.screen}>
      <ReaderBar
        title={title}
        chapter={chapterAt(open?.chapters ?? [], position.index)}
        pages={position.pages}
        progress={position.progress}
        backTo={bookPath(bookId)}
        onContents={() => setPanel('contents')}
        onAppearance={() => setPanel('appearance')}
        pageTurns={
          isPhone && open !== null && failure === null
            ? {
                atStart: position.atStart,
                atEnd: position.atEnd,
                onPrevious: goPrevious,
                onNext: goNext,
              }
            : null
        }
      />
      {panel === 'contents' && (
        <ContentsDrawer
          chapters={open?.chapters ?? []}
          currentIndex={position.index}
          onChoose={chooseChapter}
          onClose={() => setPanel(null)}
        />
      )}
      {panel === 'appearance' && (
        <AppearanceMenu
          value={appearance}
          onChange={chooseAppearance}
          onClose={() => setPanel(null)}
        />
      )}
      <div className={styles.body}>
        {/*
          Never hidden while opening. epub.js measures this element to size the page it renders
          inside, and a `display: none` box measures zero — which produced a reader that had
          loaded the whole book and drew none of it. The overlay covers it instead.
        */}
        <div
          ref={host}
          className={`${styles.page} ${styles[appearance.width]}`}
          role="region"
          aria-label={title}
          aria-busy={open === null}
          hidden={failure !== null}
        />
        {open !== null && failure === null && !isPhone && (
          <PageArrows
            atStart={position.atStart}
            atEnd={position.atEnd}
            onPrevious={goPrevious}
            onNext={goNext}
          />
        )}
        {open !== null && failure === null && returnTo !== null && (
          <ReturnToPlace pages={returnTo.pages} onReturn={place.goBack} onStay={place.stayHere} />
        )}
        {(failure !== null || open === null) && (
          <div className={styles.overlay}>
            <div className={styles.overlayColumn}>
              {book.isError ? (
                <BookNotLoaded error={book.error} onRetry={() => void book.refetch()} />
              ) : failure ? (
                <ErrorBlock
                  message={failure.message}
                  onRetry={failure.kind === 'download' ? retry : undefined}
                  action={
                    failure.kind === 'parse' ? (
                      <Link className={styles.backLink} to={bookPath(bookId)}>
                        Back to the book
                      </Link>
                    ) : undefined
                  }
                />
              ) : (
                <OpeningSkeleton />
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function BackToLibrary() {
  return (
    <Link className={styles.backLink} to={routes.library}>
      Back to the library
    </Link>
  )
}

/** The book's record could not be fetched, so there is nothing to open. */
function BookNotLoaded({ error, onRetry }: { error: Error; onRetry: () => void }) {
  const { message, retryable } = bookLoadFailure(error)
  return retryable ? (
    <ErrorBlock message={message} onRetry={onRetry} />
  ) : (
    <ErrorBlock message={message} action={<BackToLibrary />} />
  )
}

/** Prose-shaped placeholder lines, and after two seconds a word about why. */
function OpeningSkeleton() {
  const [visible, setVisible] = useState(false)
  const [slow, setSlow] = useState(false)

  useEffect(() => {
    const show = setTimeout(() => setVisible(true), 200)
    const nag = setTimeout(() => setSlow(true), 2000)
    return () => {
      clearTimeout(show)
      clearTimeout(nag)
    }
  }, [])

  if (!visible) return null
  return (
    <div>
      {[92, 100, 96, 88, 100, 70].map((width, index) => (
        <div key={index} className={styles.skeletonLine} style={{ width: `${width}%` }} />
      ))}
      {slow && <p className={styles.slowNote}>Downloading the book. Large books take a moment.</p>}
    </div>
  )
}
