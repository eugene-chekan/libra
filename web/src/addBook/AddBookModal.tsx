import { useState, type DragEvent } from 'react'
import { Link } from 'react-router-dom'

import { ApiError, messageFor } from '../api/errors'
import type { Book } from '../api/types'
import {
  BookFields,
  bookFieldsToPatch,
  bookFieldsValuesFrom,
  checkBookFields,
  type BookFieldsValues,
} from '../book/BookFields'
import { BookTags } from '../book/BookTags'
import { MoveToShelfButton } from '../book/MoveToShelfButton'
import { useBook, useSetBookState, useUpdateBook } from '../book/useBook'
import { BookCover } from '../library/BookCover'
import { useShelves } from '../library/useShelves'
import { bookPath } from '../routes'
import { useSession } from '../session/SessionProvider'
import { ErrorBlock } from '../widgets/ErrorBlock'
import { Icon } from '../widgets/Icon'
import { Modal, ModalFooter } from '../widgets/Modal'
import styles from './AddBookModal.module.css'
import { BatchStep } from './BatchStep'
import { useUploadBook } from './useUploadBook'

/** Drop an EPUB, then confirm or correct what the server parsed out of it. */
export function AddBookModal({ onClose }: { onClose: () => void }) {
  const [uploadedId, setUploadedId] = useState<number | null>(null)
  const [batch, setBatch] = useState<File[] | null>(null)
  const [uploadError, setUploadError] = useState<UploadError | null>(null)
  const upload = useUploadBook()

  async function handleFile(file: File) {
    setUploadError(null)
    try {
      const book = await upload.mutateAsync(file)
      setUploadedId(book.id)
    } catch (caught) {
      setUploadError({
        message: messageFor(caught),
        bookId: caught instanceof ApiError ? caught.bookId : null,
      })
    }
  }

  function handleFiles(files: File[]) {
    const [first, ...rest] = files
    if (!first) return
    if (rest.length === 0) void handleFile(first)
    else setBatch(files)
  }

  return (
    <Modal title="Add Book" width={batch ? 560 : 480} onClose={onClose}>
      {batch ? (
        <BatchStep files={batch} onDone={onClose} />
      ) : uploadedId === null ? (
        <DropStep
          uploading={upload.isPending}
          error={uploadError}
          onFiles={handleFiles}
          onCancel={onClose}
        />
      ) : (
        <ConfirmStep bookId={uploadedId} onDone={onClose} />
      )}
    </Modal>
  )
}

/** Why the upload failed and, for a file the library already has, which book that is. */
interface UploadError {
  message: string
  bookId: number | null
}

interface DropStepProps {
  uploading: boolean
  error: UploadError | null
  onFiles: (files: File[]) => void
  onCancel: () => void
}

function DropStep({ uploading, error, onFiles, onCancel }: DropStepProps) {
  const [dragOver, setDragOver] = useState(false)

  function handleDrop(event: DragEvent<HTMLInputElement>) {
    event.preventDefault()
    setDragOver(false)
    onFiles([...event.dataTransfer.files])
  }

  return (
    <>
      <label className={dragOver ? `${styles.dropzone} ${styles.dragOver}` : styles.dropzone}>
        {/* The handlers sit on the input, the one interactive element here —
            a `<label>` or `<div>` carrying them would need a role it does
            not otherwise have, and the input is a valid drop target on its
            own. */}
        <input
          type="file"
          accept=".epub"
          multiple
          className={styles.hiddenInput}
          disabled={uploading}
          onChange={(event) => {
            const files = [...(event.target.files ?? [])]
            event.target.value = ''
            onFiles(files)
          }}
          onDragOver={(event) => {
            event.preventDefault()
            setDragOver(true)
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
        />
        <Icon name="upload" size={28} />
        <p className={styles.prompt}>
          {uploading
            ? 'Uploading…'
            : dragOver
              ? 'Drop it here'
              : 'Drag an EPUB here, or click to browse'}
        </p>
      </label>

      {error && (
        <ErrorBlock
          message={error.message}
          action={
            error.bookId !== null && (
              <Link to={bookPath(error.bookId)} onClick={onCancel}>
                Open the book
              </Link>
            )
          }
        />
      )}

      <ModalFooter>
        <button type="button" className={styles.cancel} onClick={onCancel}>
          Cancel
        </button>
      </ModalFooter>
    </>
  )
}

function ConfirmStep({ bookId, onDone }: { bookId: number; onDone: () => void }) {
  const book = useBook(bookId)

  if (book.isPending) return null
  if (book.isError) {
    return <ErrorBlock message={messageFor(book.error)} onRetry={() => void book.refetch()} />
  }

  return <ConfirmForm book={book.data} onDone={onDone} />
}

function ConfirmForm({ book, onDone }: { book: Book; onDone: () => void }) {
  const { status } = useSession()
  const shelves = useShelves().data ?? []
  const setState = useSetBookState(book.id)
  const update = useUpdateBook(book.id)
  const isAdmin = status.status === 'signed-in' && status.user.is_admin

  const [parsed] = useState(() => bookFieldsValuesFrom(book))
  const [values, setValues] = useState(parsed)
  const [saveError, setSaveError] = useState<string | null>(null)

  /** Shelf and tags save the moment they change, so Done is where the fields save too. */
  async function finish() {
    if (!changedFrom(parsed, values)) {
      onDone()
      return
    }

    const problem = checkBookFields(values)
    if (problem) {
      setSaveError(problem)
      return
    }

    setSaveError(null)
    try {
      await update.mutateAsync(bookFieldsToPatch(values))
    } catch (caught) {
      setSaveError(messageFor(caught))
      return
    }
    onDone()
  }

  return (
    <>
      <div className={styles.scroller}>
        <div className={styles.cover}>
          <BookCover id={book.id} title={book.title} coverVersion={book.cover_version} />
        </div>

        <div className={styles.fields}>
          <BookFields values={values} onChange={setValues} disabled={!isAdmin} />
          {saveError && <ErrorBlock message={saveError} />}
        </div>

        <div className={styles.row}>
          <MoveToShelfButton
            shelves={shelves}
            currentShelfId={book.shelf_id}
            onSelect={(shelfId) => setState.mutate({ shelf_id: shelfId })}
          />
        </div>

        <BookTags book={book} />
      </div>

      <ModalFooter>
        <button
          type="button"
          className={styles.done}
          disabled={update.isPending}
          onClick={() => void finish()}
        >
          Done
        </button>
      </ModalFooter>
    </>
  )
}

function changedFrom(before: BookFieldsValues, after: BookFieldsValues): boolean {
  return (Object.keys(before) as (keyof BookFieldsValues)[]).some(
    (key) => before[key] !== after[key]
  )
}
