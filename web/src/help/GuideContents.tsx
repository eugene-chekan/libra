import { useState } from 'react'

import { Icon } from '../widgets/Icon'
import styles from './GuideContents.module.css'
import type { GuideSection } from './userGuide'

/** The guide's sections as links: a column beside a wide page, and a list that opens on a narrow one. */
export function GuideContents({ sections }: { sections: GuideSection[] }) {
  const [open, setOpen] = useState(false)

  return (
    <nav className={styles.contents} aria-label="On this page">
      <p className={styles.title} aria-hidden="true">
        On this page
      </p>
      <button
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        onClick={() => setOpen((wasOpen) => !wasOpen)}
      >
        On this page
        <Icon name={open ? 'chevron-up' : 'chevron-down'} size={14} />
      </button>
      <ul className={open ? styles.list : `${styles.list} ${styles.closed}`}>
        {sections.map(({ id, title, level }) => (
          <li key={id} className={level === 3 ? styles.nested : undefined}>
            <a href={`#${id}`} className={styles.link} onClick={() => setOpen(false)}>
              {title}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  )
}
