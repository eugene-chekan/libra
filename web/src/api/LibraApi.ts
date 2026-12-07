import type {
  Book,
  BookList,
  BookPatch,
  BookSearchParams,
  BookStateWrite,
  CurrentUser,
  Health,
  KindleDelivery,
  InstanceSettings,
  InstanceSettingsPatch,
  ExperimentOverview,
  ExperimentQuestion,
  ExperimentSearchRequest,
  ExperimentSearchResult,
  LibrarianProgress,
  LibrarianStatus,
  MaintenanceReport,
  Note,
  NoteDraft,
  Shelf,
  ShelfCreate,
  ShelfPatch,
  Tag,
  TagCreate,
  TagPatch,
  User,
  UserCreate,
  UserPatch,
} from './types'

/** Everything the client can ask the server for. */
export interface LibraApi {
  /** Registers the one handler that runs on every 401 the server returns. */
  setOnUnauthorized(handler: (() => void) | null): void

  /**
   * `GET /health` — outside the `/api` prefix, and the only call that is. It answers before
   * anyone signs in, which is what makes it usable as a health check at all.
   */
  health(): Promise<Health>

  /** `POST /api/auth/login`. */
  login(username: string, password: string): Promise<User>

  /** `POST /api/auth/logout`. */
  logout(): Promise<void>

  /** `GET /api/auth/me`. */
  me(): Promise<CurrentUser>

  /** `PATCH /api/users/{id}`. */
  updateUser(id: number, patch: UserPatch): Promise<User>

  /** `GET /api/users`. Admin only. */
  listUsers(): Promise<User[]>

  /** `POST /api/users`. Admin only. */
  createUser(user: UserCreate): Promise<User>

  /** `DELETE /api/users/{id}`. Admin only; refuses the caller's own id. */
  deleteUser(id: number): Promise<void>

  /** `GET /api/maintenance`. Admin only. */
  getMaintenance(): Promise<MaintenanceReport>

  /** `POST /api/maintenance/prune-sessions`. Admin only; answers how many went. */
  pruneSessions(): Promise<number>

  /** `POST /api/maintenance/vacuum`. Admin only; answers how many bytes came back. */
  vacuum(): Promise<number>

  /** `DELETE /api/maintenance/orphans/{name}`. Admin only; refuses a file a book points at. */
  deleteOrphan(name: string): Promise<void>

  /** `GET /api/settings`. Admin only. */
  getSettings(): Promise<InstanceSettings>

  /** `PATCH /api/settings`. Admin only; refuses an empty model or a passage count out of range. */
  updateSettings(patch: InstanceSettingsPatch): Promise<InstanceSettings>

  /** `GET /api/settings/librarian`. Admin only. */
  getLibrarianProgress(): Promise<LibrarianProgress>

  /** `POST /api/settings/librarian/retry`. Admin only. */
  retryLibrarian(): Promise<LibrarianProgress>

  /** `GET /api/librarian/status`. Any reader. */
  getLibrarianStatus(): Promise<LibrarianStatus>

  /** `GET /api/experiment`: the experiment's design, settings and results. Any reader. */
  getExperiment(): Promise<ExperimentOverview>

  /** `GET /api/experiment/questions`: every question the main run used. Any reader. */
  getExperimentQuestions(): Promise<ExperimentQuestion[]>

  /** `POST /api/experiment/search`. Refuses an unknown question id (404) or method (422). */
  searchExperiment(request: ExperimentSearchRequest): Promise<ExperimentSearchResult>

  /** `GET /api/books`. */
  listBooks(params?: BookSearchParams): Promise<BookList>

  /** `POST /api/books/upload` — creates a book from an EPUB, deriving metadata from the file. */
  uploadBook(file: File): Promise<Book>

  /** `GET /api/tags`. */
  listTags(): Promise<Tag[]>

  /** `POST /api/tags`. */
  createTag(tag: TagCreate, makeGlobal?: boolean): Promise<Tag>

  /** `PATCH /api/tags/{id}`. */
  updateTag(id: number, patch: TagPatch): Promise<Tag>

  /** `DELETE /api/tags/{id}`. */
  deleteTag(id: number): Promise<void>

  /** `GET /api/shelves`. */
  listShelves(): Promise<Shelf[]>

  /** `POST /api/shelves`. */
  createShelf(shelf: ShelfCreate): Promise<Shelf>

  /** `PATCH /api/shelves/{id}`. */
  updateShelf(id: number, patch: ShelfPatch): Promise<Shelf>

  /** `DELETE /api/shelves/{id}`. */
  deleteShelf(id: number): Promise<void>

  /** `PUT /api/shelves/order`. */
  reorderShelves(shelfIds: number[]): Promise<Shelf[]>

  /**
   * `GET /api/books/{id}/cover`, as a URL rather than a fetch — the caller hands this straight
   * to an `<img src>`. `version` is the book's `cover_version`. A new picture gets a new
   * address; with one fixed address, the browser keeps drawing the picture it already has.
   */
  coverUrl(id: number, version: string): string

  /** `PUT /api/books/{id}/cover` — replace the cover with an uploaded picture. Admin only. */
  setCover(bookId: number, file: File): Promise<Book>

  /** `POST /api/books/{id}/cover/from-url` — replace it with one fetched from a link. Admin only. */
  setCoverFromUrl(bookId: number, url: string): Promise<Book>

  /** `DELETE /api/books/{id}/cover` — drop it, so the book's own cover comes back. Admin only. */
  clearCover(bookId: number): Promise<Book>

  /** `GET /api/books/{id}`. */
  getBook(id: number): Promise<Book>

  /** `PATCH /api/books/{id}`. */
  updateBook(id: number, patch: BookPatch): Promise<Book>

  /** `DELETE /api/books/{id}`. Admin only; takes the file and every reader's notes with it. */
  deleteBook(id: number): Promise<void>

  /** `PUT /api/books/{id}/state`. */
  setBookState(id: number, state: BookStateWrite): Promise<Book>

  /** `POST /api/books/{id}/send-to-kindle`. */
  sendToKindle(id: number): Promise<KindleDelivery>

  /** `GET /api/books/{id}/notes`. */
  listNotes(bookId: number): Promise<Note[]>

  /** `POST /api/books/{id}/notes`. */
  createNote(bookId: number, note: NoteDraft): Promise<Note>

  /** `DELETE /api/notes/{id}`. */
  deleteNote(noteId: number): Promise<void>

  /**
   * `GET /api/books/{id}/file`, as a URL rather than a fetch, for the same reason as {@link
   * coverUrl}: the caller hands it to the browser — here an `<a download>` — and lets it do the
   * transfer.
   */
  fileUrl(id: number): string
}
