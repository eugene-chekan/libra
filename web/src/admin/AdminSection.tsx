import type { ReactNode } from 'react'

import { Icon } from '../widgets/Icon'
import styles from './AdminSection.module.css'
import type { ActionOutcome } from './useActionOutcome'

/** One titled part of an admin tab, with a line that says what it is for. */
export function AdminSection({
  title,
  hint,
  children,
}: {
  title: string
  hint: string
  children: ReactNode
}) {
  return (
    <section className={styles.section}>
      <h2 className={styles.sectionTitle}>{title}</h2>
      <p className={styles.hint}>{hint}</p>
      {children}
    </section>
  )
}

/**
 * What one action did, beside the control that did it: a tick and a word, or the server's own
 * sentence. A live region (`role="status"`), so a screen reader reads it out.
 */
export function Outcome<A extends string>({
  action,
  outcome,
}: {
  action: A
  outcome: ActionOutcome<A> | null
}) {
  if (!outcome || outcome.action !== action) return null
  return (
    <p className={outcome.ok ? styles.succeeded : styles.failed} role="status">
      <Icon name={outcome.ok ? 'check' : 'x'} size={14} />
      {outcome.said}
    </p>
  )
}
