import { useEffect } from 'react'
import Markdown, { type Components } from 'react-markdown'
import { useLocation } from 'react-router-dom'

import { useSession } from '../session/SessionProvider'
import shell from '../shell/AppShell.module.css'
import { GuideContents } from './GuideContents'
import styles from './HelpScreen.module.css'
import { guideFor, sectionsOf, slugOf } from './userGuide'

// Outside the component, so each render passes the same components and React keeps the elements.
const COMPONENTS: Components = {
  h1: ({ children }) => <h1 className={shell.pageTitle}>{children}</h1>,
  h2: ({ children }) => <h2 id={slugOf(String(children))}>{children}</h2>,
  h3: ({ children }) => <h3 id={slugOf(String(children))}>{children}</h3>,
}

/** The user guide, from docs/user-guide.md. A reader who is not an admin gets no admin part. */
export function HelpScreen() {
  const { status } = useSession()
  const { hash } = useLocation()
  const isAdmin = status.status === 'signed-in' && status.user.is_admin
  const guide = guideFor(isAdmin)

  // The browser looks for the section in the address before this screen has loaded.
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView()
  }, [hash])

  return (
    <div className={styles.page}>
      <div className={styles.layout}>
        <GuideContents sections={sectionsOf(guide)} />
        <article className={styles.guide}>
          <Markdown components={COMPONENTS}>{guide}</Markdown>
        </article>
      </div>
    </div>
  )
}
