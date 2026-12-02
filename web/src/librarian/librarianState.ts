import type { LibrarianStatus } from '../api/types'

/** One sentence for the librarian's state, as the admin page says it. */
export function adminStateText(status: LibrarianStatus): string {
  switch (status.state) {
    case 'off':
      return 'The librarian is off. Readers cannot ask it anything.'
    case 'no_llm':
      return 'The librarian is on, but no LLM API key is set. It starts once a key is saved.'
    case 'downloading':
      return 'The librarian is getting ready: it is downloading its search model (0.21 GB).'
    case 'model_failed':
      return 'The search model could not be loaded. See the error below, then try again.'
    case 'indexing':
      return `The librarian is indexing the library: ${status.indexed} of ${status.books} books ready.`
    case 'ready':
      return 'The librarian is ready: every book is indexed.'
  }
}

/** The short line the librarian panel shows a reader; none once every book is indexed. */
export function panelStateText(status: LibrarianStatus): string | null {
  switch (status.state) {
    case 'off':
      return 'The librarian is off. An admin can turn it on.'
    case 'no_llm':
      return 'The librarian is not set up yet. An admin can finish it in the settings.'
    case 'downloading':
      return 'The librarian is getting ready. Ask again in a few minutes.'
    case 'model_failed':
      return status.indexed > 0
        ? 'The librarian searches by words only for now.'
        : 'The librarian could not get ready. An admin can see why in the settings.'
    case 'indexing':
      return `Indexing your library: ${status.indexed} of ${status.books} books ready. Answers come from those for now.`
    case 'ready':
      return null
  }
}
