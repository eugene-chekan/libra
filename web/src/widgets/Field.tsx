import type { ReactNode } from 'react'

import styles from './Field.module.css'

/** A labelled text box, with a line under it that explains it. */
export function Field({
  id,
  label,
  value,
  onChange,
  type = 'text',
  autoComplete = type === 'password' ? 'new-password' : 'off',
  placeholder,
  hint,
  action,
}: {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  type?: 'text' | 'password'
  /** What a password manager may fill in. */
  autoComplete?: string
  placeholder?: string
  hint?: string
  /** A small button beside the hint, such as taking the field back to the environment. */
  action?: ReactNode
}) {
  return (
    <div className={styles.field}>
      <label className={styles.label} htmlFor={id}>
        {label}
      </label>
      <input
        id={id}
        className={styles.input}
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        autoComplete={autoComplete}
        placeholder={placeholder}
        aria-describedby={hint ? `${id}-hint` : undefined}
      />
      {hint && (
        <div className={styles.hintRow}>
          <p id={`${id}-hint`} className={styles.fieldHint}>
            {hint}
          </p>
          {action}
        </div>
      )}
    </div>
  )
}
