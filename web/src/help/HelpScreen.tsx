import Markdown, { type Components } from 'react-markdown'

import { useSession } from '../session/SessionProvider'
import shell from '../shell/AppShell.module.css'
import styles from './HelpScreen.module.css'
import { guideFor } from './userGuide'

// Outside the component, so each render passes the same components and React keeps the elements.
const COMPONENTS: Components = {
  h1: ({ children }) => <h1 className={shell.pageTitle}>{children}</h1>,
}

/** The user guide, from docs/user-guide.md. A reader who is not an admin gets no admin part. */
export function HelpScreen() {
  const { status } = useSession()
  const isAdmin = status.status === 'signed-in' && status.user.is_admin
  return (
    <article className={styles.guide}>
      <Markdown components={COMPONENTS}>{guideFor(isAdmin)}</Markdown>
    </article>
  )
}
