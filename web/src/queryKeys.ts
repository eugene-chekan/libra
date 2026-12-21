import type { BookSearchParams } from './api/types'

/** Every TanStack Query cache key, so a query and the writes that refresh it name the same key. */
export const queryKeys = {
  /** Every book list, whatever its filter: refreshing this refreshes all of them. */
  books: ['books'] as const,
  /** One filtered book list. */
  bookList: (params: BookSearchParams) => ['books', params] as const,
  book: (id: number) => ['book', id] as const,
  notes: (bookId: number) => ['notes', bookId] as const,
  shelves: ['shelves'] as const,
  tags: ['tags'] as const,
  users: ['users'] as const,
  /** One reader's own numbers, so the next reader on this browser never sees them. */
  readingNumbers: (userId: number) => ['reading-numbers', userId] as const,
  maintenance: ['maintenance'] as const,
  events: ['events'] as const,
  settings: ['settings'] as const,
  health: ['health'] as const,
}
