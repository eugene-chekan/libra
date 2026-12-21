import type { ReactNode } from 'react'

import styles from './Counts.module.css'

/** A row of numbers, each in its own tile. Holds `Count`s. */
export function Counts({ children }: { children: ReactNode }) {
  return <dl className={styles.counts}>{children}</dl>
}

/** One number and what it counts. */
export function Count({ label, value }: { label: string; value: number | string }) {
  return (
    <div className={styles.count}>
      <dt className={styles.countLabel}>{label}</dt>
      <dd className={styles.countValue}>{value}</dd>
    </div>
  )
}
