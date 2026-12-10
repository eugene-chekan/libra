import { Link } from 'react-router-dom'

import { useShelves } from '../library/useShelves'
import { bookPath } from '../routes'
import { ModalFooter } from '../widgets/Modal'
import styles from './AddBookModal.module.css'
import { useBatchUpload, type BatchRow } from './useBatchUpload'

/** The list of a many-file upload: one row for each file, with what happened to it. */
export function BatchStep({ files, onDone }: { files: File[]; onDone: () => void }) {
  const { rows, shelfId, chooseShelf } = useBatchUpload(files)
  const mine = (useShelves().data ?? []).filter((shelf) => shelf.editable)

  return (
    <>
      <label className={styles.shelfChoice}>
        Shelf
        <select
          value={shelfId ?? ''}
          onChange={(event) =>
            chooseShelf(event.target.value === '' ? null : Number(event.target.value))
          }
        >
          <option value="">No shelf</option>
          {mine.map((shelf) => (
            <option key={shelf.id} value={shelf.id}>
              {shelf.name}
            </option>
          ))}
        </select>
      </label>

      <div className={styles.scroller}>
        <ul aria-label="Files" className={styles.batch}>
          {rows.map((row, index) => (
            // A file's place in the batch never changes, and two files may share a name.
            <li key={index} className={styles.batchRow}>
              <span className={styles.fileName}>{row.file.name}</span>
              <RowStatus row={row} onOpen={onDone} />
            </li>
          ))}
        </ul>
      </div>

      <ModalFooter>
        <button type="button" className={styles.done} onClick={onDone}>
          Done
        </button>
      </ModalFooter>
    </>
  )
}

function RowStatus({ row, onOpen }: { row: BatchRow; onOpen: () => void }) {
  switch (row.status) {
    case 'waiting':
      return <span className={styles.status}>Waiting</span>
    case 'adding':
      return <span className={styles.status}>Adding…</span>
    case 'added':
      return (
        <span className={styles.status}>
          <span>Added</span>{' '}
          <Link to={bookPath(row.book.id)} onClick={onOpen}>
            {row.book.title}
          </Link>
          {row.shelfError && (
            <span className={styles.rowError}>Not put on the shelf: {row.shelfError}</span>
          )}
        </span>
      )
    case 'duplicate':
      return (
        <span className={styles.status}>
          <span>Already in your library</span>{' '}
          <Link to={bookPath(row.bookId)} onClick={onOpen}>
            Open the book
          </Link>
        </span>
      )
    case 'failed':
      return <span className={styles.rowError}>{row.message}</span>
  }
}
