/** Every route path in the client, in one place. */
export const routes = {
  login: '/login',
  library: '/library',
  shelves: '/shelves',
  admin: '/admin',
  adminUsers: '/admin/users',
  adminMaintenance: '/admin/maintenance',
  adminSettings: '/admin/settings',
  adminEvents: '/admin/events',
  /** The signed-in reader's own page. */
  profile: '/profile',
  /** The user guide. */
  help: '/help',
  /** One book. */
  book: '/books/:id',
  /** The reader. */
  reader: '/books/:id/read',
} as const

/** The address of one book's detail screen. */
export function bookPath(id: number): string {
  return `/books/${id}`
}

/** Where the Read button goes. */
export function readerPath(id: number): string {
  return `/books/${id}/read`
}

/** Primary navigation, in the order the sidebar shows it. */
export const primaryNav = [
  { to: routes.library, label: 'Library', icon: 'grid' },
  { to: routes.shelves, label: 'Shelves', icon: 'shelves' },
] as const
