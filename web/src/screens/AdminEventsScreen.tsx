import { eventText } from '../admin/eventText'
import { useEvents } from '../admin/useEvents'
import { messageFor } from '../api/errors'
import { EmptyState } from '../widgets/EmptyState'
import { ErrorBlock } from '../widgets/ErrorBlock'
import { SkeletonDelay, SkeletonRows } from '../widgets/Skeleton'
import sectionStyles from '../widgets/Section.module.css'
import styles from './AdminEventsScreen.module.css'

/** `/admin/events` — who did what on this installation, newest first. */
export function AdminEventsScreen() {
  const events = useEvents()
  const items = events.data?.pages.flatMap((page) => page.items) ?? []

  return (
    <>
      <p className={sectionStyles.hint}>
        Sign-ins, and changes to books, accounts and settings. What people read is not here. Each
        entry is deleted after 90 days.
      </p>

      {events.isPending && (
        <SkeletonDelay>
          <SkeletonRows rows={6} height="38px" />
        </SkeletonDelay>
      )}

      {events.isSuccess && items.length === 0 && <EmptyState title="Nothing has happened yet" />}

      {items.length > 0 && (
        <ul className={styles.list} aria-label="Events">
          {items.map((event) => (
            <li key={event.id} className={styles.row}>
              <span className={styles.text}>{eventText(event)}</span>
              <time className={styles.time} dateTime={event.created_at}>
                {new Date(event.created_at).toLocaleString(undefined, {
                  dateStyle: 'medium',
                  timeStyle: 'short',
                })}
              </time>
            </li>
          ))}
        </ul>
      )}

      {events.isError && (
        <ErrorBlock message={messageFor(events.error)} onRetry={() => void events.refetch()} />
      )}

      {events.hasNextPage && (
        <button
          type="button"
          className={sectionStyles.action}
          disabled={events.isFetchingNextPage}
          onClick={() => void events.fetchNextPage()}
        >
          Show older
        </button>
      )}
    </>
  )
}
