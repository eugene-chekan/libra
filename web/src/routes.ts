/** Every route path in the client, in one place. */
export const routes = {
  login: '/login',
  library: '/library',
  shelves: '/shelves',
  /** The diploma's retrieval experiment: its design, results, and its six search methods. */
  experiment: '/experiment',
  admin: '/admin',
  adminUsers: '/admin/users',
  adminMaintenance: '/admin/maintenance',
  adminLibrarian: '/admin/librarian',
  /** One book. */
  book: '/books/:id',
  /** The reader. */
  reader: '/books/:id/read',
} as const

/** The address of one book's detail screen. */
export function bookPath(id: number): string {
  return `/books/${id}`
}

/** The reader's search parameter that names a spine item to open at, counting from zero. */
export const READER_CHAPTER = 'chapter'

/** Where the Read button goes, or, with a spine index, where a found passage opens. */
export function readerPath(id: number, chapter?: number): string {
  const path = `/books/${id}/read`
  return chapter === undefined ? path : `${path}?${READER_CHAPTER}=${chapter}`
}

/** Primary navigation, in the order the sidebar shows it. */
export const primaryNav = [
  { to: routes.library, label: 'Library', icon: 'grid' },
  { to: routes.shelves, label: 'Shelves', icon: 'shelves' },
  { to: routes.experiment, label: 'Experiment', icon: 'chart' },
] as const
