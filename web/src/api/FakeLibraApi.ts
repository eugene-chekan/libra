import { latestYear, MIN_YEAR } from '../book/BookFields'
import { checkKindleEmail } from '../widgets/KindleEmailModal'
import { ApiError } from './errors'
import {
  fakeExperimentAnswer,
  fakeExperimentOverview,
  fakeExperimentQuestions,
  type FakeExperiment,
} from './fakeExperiment'
import {
  EXPERIMENT_METHODS,
  LIBRARIAN_METHODS,
  LLM_METHODS,
  MAX_EXPERIMENT_PASSAGES,
  MAX_PASSAGES,
} from './types'
import type { LibraApi } from './LibraApi'
import type {
  ExperimentOverview,
  ExperimentQuestion,
  ExperimentSearchRequest,
  ExperimentSearchResult,
  Book,
  BookList,
  BookPatch,
  BookSearchParams,
  BookStateWrite,
  CurrentUser,
  Health,
  IndexFailure,
  InstanceSettings,
  InstanceSettingsPatch,
  KindleDelivery,
  LibrarianMethod,
  LibrarianProgress,
  LibrarianState,
  LibrarianStatus,
  MaintenanceReport,
  MissingFile,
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

/** A user in the fake, plus the password only the fake knows. */
export interface FakeUser extends User {
  password: string
}

let nextId = 1

/** Builds a user for a test, with sensible values for everything unstated. */
export function fakeUser(overrides: Partial<FakeUser> = {}): FakeUser {
  const id = overrides.id ?? nextId++
  return {
    id,
    username: `reader${id}`,
    is_admin: false,
    kindle_email: null,
    created_at: '2026-08-22T10:00:00Z',
    password: 'correct-horse',
    ...overrides,
  }
}

/** `BookRead` flattens shelf, tag and rating into one object, so the fake keeps one object too. */
export type FakeBook = Book

let nextBookId = 1

/** Builds a book for a test. `has_cover` and `cover_version` always agree, as on the server. */
export function fakeBook(overrides: Partial<FakeBook> = {}): FakeBook {
  const id = overrides.id ?? nextBookId++
  const coverVersion = overrides.cover_version ?? (overrides.has_cover ? `fake-cover-${id}` : null)
  return {
    id,
    title: `Book ${id}`,
    author: 'An Author',
    format: 'epub',
    year: null,
    blurb: null,
    pages: null,
    tag_ids: [],
    shelf_id: null,
    rating: 0,
    progress: 0,
    position: null,
    last_sent_at: null,
    ...overrides,
    cover_version: coverVersion,
    has_cover: coverVersion !== null,
  }
}

/** A note in the fake, plus the owner the API never publishes. */
export interface FakeNote extends Note {
  /** Whose note it is. */
  user_id: number
}

let nextNoteId = 1

export function fakeNote(overrides: Partial<FakeNote> = {}): FakeNote {
  const id = overrides.id ?? nextNoteId++
  return {
    id,
    user_id: 1,
    book_id: 1,
    text: `Note ${id}`,
    page: null,
    created_at: '2026-08-22T10:00:00Z',
    ...overrides,
  }
}

let nextTagId = 1

export function fakeTag(overrides: Partial<Tag> = {}): Tag {
  const id = overrides.id ?? nextTagId++
  return {
    id,
    name: `tag${id}`,
    owner_id: null,
    is_global: true,
    book_count: 0,
    editable: false,
    ...overrides,
  }
}

let nextShelfId = 1

export function fakeShelf(overrides: Partial<Shelf> = {}): Shelf {
  const id = overrides.id ?? nextShelfId++
  return {
    id,
    owner_id: 1,
    owner_username: 'reader1',
    name: `Shelf ${id}`,
    visibility: 'private',
    book_count: 0,
    editable: true,
    ...overrides,
  }
}

/** A file in the library directory, as the fake keeps it. */
export interface FakeLibraryFile {
  name: string
  size_bytes: number
  modified_at: string
  /** True when a book points at it, which is what stops it being an orphan. */
  usedByBook?: boolean
}

interface FakeOptions {
  users?: FakeUser[]
  /** Who is already signed in when the test starts. */
  signedInAs?: FakeUser | null
  /** The instance's send-from address, as `/auth/me` reports it. */
  kindleSender?: string | null
  books?: FakeBook[]
  tags?: Tag[]
  shelves?: Shelf[]
  notes?: FakeNote[]
  health?: Health
  /**
   * What sits in the library directory. `usedByBook` is what makes a file not an orphan — the
   * real server asks the book table, and the client's `Book` carries no `file_path` to ask with.
   */
  libraryFiles?: FakeLibraryFile[]
  /** How many sessions have expired. The fake keeps no session table to count. */
  expiredSessions?: number
  /** Books whose file is gone. Stated rather than derived: the client's `Book` has no path. */
  missingFiles?: MissingFile[]
  /** What a vacuum would give back. The fake has no file to shrink. */
  reclaimableBytes?: number
  /** What the mail server does with the next send. */
  kindleFailure?: string | null
  /**
   * What the next cover-from-link request is refused with. Stands in for the checks the fake
   * cannot make — a private address, a body that is not a picture — the way `kindleFailure`
   * stands in for a delivery it cannot produce.
   */
  coverFailure?: string | null
  /**
   * What the next `uploadBook` "parses" out of the file, since the fake cannot read real EPUB
   * bytes. Unset fields fall back to a name derived from the filename.
   */
  uploadMetadata?: Partial<FakeBook> | null
  /** What `uploadBook` refuses with, for the errors only real file content can trigger. */
  uploadFailure?: { status: number; detail: string } | null
  /** The stored instance settings, with the key itself, which the real server never sends back. */
  settings?: Partial<FakeSettings>
  /**
   * How far indexing has come once the librarian is on and has a key. Stated rather than derived:
   * the fake has no model and no chunks. `off` and `no_llm` come from `settings`, as on the server.
   */
  librarian?: Partial<FakeLibrarian>
  /** The experiment page; by default a finished run with one book in the library. */
  experiment?: Partial<FakeExperiment>
}

export interface FakeSettings {
  librarian_enabled: boolean
  llm_model: string
  llm_api_key: string | null
  librarian_passages: number
  librarian_method: LibrarianMethod
}

export interface FakeLibrarian {
  state: Exclude<LibrarianState, 'off' | 'no_llm'>
  indexed: number
  current_book: string | null
  model_error: string | null
  failures: IndexFailure[]
}

/** The in-memory server. It enforces the real one's rules, including the surprising ones. */
/**
 * What the HTTP client makes of the server's answer to a field that fails its check: a 422 whose
 * `detail` is a list, not a sentence, so `readDetail` falls back to the status line.
 */
const FIELD_CHECK_FAILED = 'Request failed (422).'

/** The server's rule for a title or an author: trimmed, and never empty. */
function requiredText(value: string): string {
  const trimmed = value.trim()
  if (!trimmed) throw new ApiError(422, FIELD_CHECK_FAILED)
  return trimmed
}

/** A file's SHA-256 in hex, as the server stores it. */
async function sha256(file: File): Promise<string> {
  const digest = await crypto.subtle.digest('SHA-256', new Uint8Array(await file.arrayBuffer()))
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('')
}

/** The server's rule for a year: none, or inside its range. */
function plausibleYear(value: number | null): number | null {
  if (value !== null && (value < MIN_YEAR || value > latestYear())) {
    throw new ApiError(422, FIELD_CHECK_FAILED)
  }
  return value
}

/** The server's rule for a Kindle address: trimmed, empty means none, and it must look like one. */
function kindleAddress(value: string | null | undefined): string | null {
  const trimmed = (value ?? '').trim()
  if (!trimmed) return null
  if (checkKindleEmail(trimmed) !== null) throw new ApiError(422, FIELD_CHECK_FAILED)
  return trimmed
}

export class FakeLibraApi implements LibraApi {
  private handler: (() => void) | null = null

  readonly users: FakeUser[]
  readonly kindleSender: string | null
  /** Which user the session cookie belongs to. */
  signedInId: number | null
  readonly books: FakeBook[]
  readonly tags: Tag[]
  readonly shelves: Shelf[]
  readonly notes: FakeNote[]
  /** What `health()` answers. Named apart from the method it feeds. */
  readonly healthReport: Health
  readonly libraryFiles: FakeLibraryFile[]
  readonly expiredSessions: number
  readonly missingFiles: MissingFile[]
  readonly reclaimableBytes: number
  /** Settable mid-test, so one send can fail and the next succeed. */
  kindleFailure: string | null
  /** Settable mid-test, so a cover link can be refused with a chosen message. */
  coverFailure: string | null
  /** Covers written so far, so each write gets a version that no earlier write had. */
  private coverWrites = 0
  /** Each uploaded book's file hash, as the server keeps `sha256` in `book_metadata`. */
  private readonly fileHashes = new Map<number, string>()
  /** Settable mid-test, so each upload in a test can "parse" to something different. */
  uploadMetadata: Partial<FakeBook> | null
  /** Settable mid-test, for the one upload that should fail. */
  uploadFailure: { status: number; detail: string } | null

  /** The stored settings, key included; settable mid-test. */
  settings: FakeSettings
  /** How far indexing has come; settable mid-test. */
  librarian: FakeLibrarian
  /** The experiment page's data and search; settable mid-test. */
  experiment: FakeExperiment

  /** Every call this fake has answered, in order. */
  readonly calls: string[] = []

  constructor({
    users = [],
    signedInAs = null,
    kindleSender = null,
    books = [],
    tags = [],
    shelves = [],
    notes = [],
    health = { status: 'ok', version: '1.2.3' },
    libraryFiles = [],
    expiredSessions = 0,
    missingFiles = [],
    reclaimableBytes = 0,
    kindleFailure = null,
    coverFailure = null,
    uploadMetadata = null,
    uploadFailure = null,
    settings = {},
    librarian = {},
    experiment = {},
  }: FakeOptions = {}) {
    this.users = users
    this.signedInId = signedInAs?.id ?? null
    this.kindleSender = kindleSender
    this.books = books
    this.tags = tags
    this.shelves = shelves
    this.notes = notes
    this.healthReport = health
    this.libraryFiles = libraryFiles
    this.expiredSessions = expiredSessions
    this.missingFiles = missingFiles
    this.reclaimableBytes = reclaimableBytes
    this.kindleFailure = kindleFailure
    this.coverFailure = coverFailure
    this.uploadMetadata = uploadMetadata
    this.uploadFailure = uploadFailure
    this.settings = {
      librarian_enabled: false,
      llm_model: 'deepseek-v4-pro',
      llm_api_key: null,
      librarian_passages: 3,
      librarian_method: 'bm25+dense',
      ...settings,
    }
    this.librarian = {
      state: 'ready',
      indexed: books.length,
      current_book: null,
      model_error: null,
      failures: [],
      ...librarian,
    }
    this.experiment = {
      overview: fakeExperimentOverview(),
      questions: fakeExperimentQuestions(),
      answer: fakeExperimentAnswer,
      ...experiment,
    }
  }

  /** Answers signed out as well as signed in, as the real one does. */
  async health(): Promise<Health> {
    this.calls.push('health')
    return this.healthReport
  }

  async getSettings(): Promise<InstanceSettings> {
    this.calls.push('getSettings')
    this.requireAdmin()
    return this.publicSettings()
  }

  /** Checks every field before storing any, as the server does; an empty key removes it. */
  async updateSettings(patch: InstanceSettingsPatch): Promise<InstanceSettings> {
    this.calls.push('updateSettings')
    this.requireAdmin()
    if (patch.llm_model !== undefined && !patch.llm_model) {
      throw new ApiError(422, 'refused value for: llm_model')
    }
    const passages = patch.librarian_passages
    if (
      passages !== undefined &&
      (!Number.isInteger(passages) || passages < 1 || passages > MAX_PASSAGES)
    ) {
      throw new ApiError(422, 'refused value for: librarian_passages')
    }
    if (
      patch.librarian_method !== undefined &&
      !(LIBRARIAN_METHODS as readonly string[]).includes(patch.librarian_method)
    ) {
      throw new ApiError(422, 'refused value for: librarian_method')
    }
    const { llm_api_key: key, ...rest } = patch
    Object.assign(this.settings, rest)
    if (key !== undefined) this.settings.llm_api_key = key || null
    return this.publicSettings()
  }

  async getLibrarianProgress(): Promise<LibrarianProgress> {
    this.calls.push('getLibrarianProgress')
    this.requireAdmin()
    return this.progress()
  }

  async retryLibrarian(): Promise<LibrarianProgress> {
    this.calls.push('retryLibrarian')
    this.requireAdmin()
    return this.progress()
  }

  async getExperiment(): Promise<ExperimentOverview> {
    this.calls.push('getExperiment')
    this.requireSession()
    return this.experiment.overview
  }

  async getExperimentQuestions(): Promise<ExperimentQuestion[]> {
    this.calls.push('getExperimentQuestions')
    this.requireSession()
    return this.experiment.overview.available ? this.experiment.questions : []
  }

  async searchExperiment(request: ExperimentSearchRequest): Promise<ExperimentSearchResult> {
    this.calls.push('searchExperiment')
    this.requireSession()
    const count = request.count ?? 5
    if (count < 1 || count > MAX_EXPERIMENT_PASSAGES) throw new ApiError(422, FIELD_CHECK_FAILED)
    const unknown = (request.methods ?? []).find(
      (method) => !(EXPERIMENT_METHODS as readonly string[]).includes(method)
    )
    if (unknown) throw new ApiError(422, `unknown method '${unknown}'`)
    if (request.question_id !== undefined) {
      if (!this.experiment.questions.some((q) => q.id === request.question_id)) {
        throw new ApiError(404, 'No question of the run has this id')
      }
    } else if (!request.question?.trim()) {
      throw new ApiError(422, "type a question, or pick one of the run's")
    }
    return this.experiment.answer(request)
  }

  async getLibrarianStatus(): Promise<LibrarianStatus> {
    this.calls.push('getLibrarianStatus')
    this.requireSession()
    const { state, books, indexed, failed, pending, methods, default_method } = this.progress()
    return { state, books, indexed, failed, pending, methods, default_method }
  }

  private publicSettings(): InstanceSettings {
    const { llm_api_key, ...rest } = this.settings
    return { ...rest, llm_api_key_set: llm_api_key !== null }
  }

  /** The server's order: off, then no key, then what indexing says. */
  private progress(): LibrarianProgress {
    const { state, indexed, failures, current_book, model_error } = this.librarian
    const books = this.books.length
    return {
      state: !this.settings.librarian_enabled
        ? 'off'
        : this.settings.llm_api_key === null
          ? 'no_llm'
          : state,
      books,
      indexed,
      failed: failures.length,
      pending: books - indexed - failures.length,
      current_book,
      model_error,
      failures,
      methods: LIBRARIAN_METHODS.filter(
        (method) => this.settings.llm_api_key !== null || !LLM_METHODS.includes(method)
      ),
      default_method: this.settings.librarian_method,
    }
  }

  async getMaintenance(): Promise<MaintenanceReport> {
    this.calls.push('getMaintenance')
    this.requireAdmin()
    return {
      books: this.books.length,
      users: this.users.length,
      shelves: this.shelves.length,
      tags: this.tags.length,
      notes: this.notes.length,
      library_bytes: this.libraryFiles.reduce((total, file) => total + file.size_bytes, 0),
      expired_sessions: this.expiredSessions,
      orphan_files: this.libraryFiles
        .filter((file) => !file.usedByBook)
        .map(({ name, size_bytes, modified_at }) => ({ name, size_bytes, modified_at })),
      missing_files: this.missingFiles,
    }
  }

  async pruneSessions(): Promise<number> {
    this.calls.push('pruneSessions')
    this.requireAdmin()
    return this.expiredSessions
  }

  async vacuum(): Promise<number> {
    this.calls.push('vacuum')
    this.requireAdmin()
    return this.reclaimableBytes
  }

  /** Refuses a file a book points at, as the server does — the report and this are two requests. */
  async deleteOrphan(name: string): Promise<void> {
    this.calls.push(`deleteOrphan:${name}`)
    this.requireAdmin()

    const index = this.libraryFiles.findIndex((file) => file.name === name)
    if (index === -1) throw new ApiError(404, 'No such file in the library')
    if (this.libraryFiles[index]?.usedByBook) {
      throw new ApiError(409, 'A book points at that file')
    }
    this.libraryFiles.splice(index, 1)
  }

  setOnUnauthorized(handler: (() => void) | null): void {
    this.handler = handler
  }

  /** One message for a wrong name and a wrong password, as the server does it. */
  async login(username: string, password: string): Promise<User> {
    this.calls.push('login')
    const user = this.users.find((u) => u.username === username && u.password === password)
    if (!user) {
      this.refuse401('Invalid username or password')
    }
    this.signedInId = user.id
    return publicUser(user)
  }

  /** Signing out twice is a 401: the endpoint depends on `current_user`. */
  async logout(): Promise<void> {
    this.calls.push('logout')
    this.requireSession()
    this.signedInId = null
  }

  async me(): Promise<CurrentUser> {
    this.calls.push('me')
    const user = this.requireSession()
    return { ...publicUser(user), kindle_sender: this.kindleSender }
  }

  /**
   * Ownership is checked before existence, which is the server's order: a reader who is not an
   * admin gets 403 even for an id that does not exist, so the endpoint cannot be used to find
   * out which accounts are real.
   */
  async updateUser(id: number, patch: UserPatch): Promise<User> {
    this.calls.push(`updateUser:${id}`)
    const caller = this.requireSession()

    if (id !== caller.id && !caller.is_admin) {
      throw new ApiError(403, 'Cannot modify another user')
    }

    const user = this.users.find((u) => u.id === id)
    if (!user) throw new ApiError(404, 'User not found')

    if ('is_admin' in patch && !caller.is_admin) {
      throw new ApiError(403, 'Only an admin can change admin status')
    }
    if (user.id === caller.id && patch.is_admin === false) {
      throw new ApiError(409, 'Cannot remove your own admin status')
    }
    if ('password' in patch) {
      if (!patch.password) throw new ApiError(422, 'Password must not be empty')
      user.password = patch.password
    }

    if ('kindle_email' in patch) user.kindle_email = kindleAddress(patch.kindle_email)
    if ('is_admin' in patch && patch.is_admin !== undefined) user.is_admin = patch.is_admin

    return publicUser(user)
  }

  async listUsers(): Promise<User[]> {
    this.calls.push('listUsers')
    const caller = this.requireSession()
    if (!caller.is_admin) throw new ApiError(403, 'Admin only')
    return this.users.map(publicUser)
  }

  async createUser(newUser: UserCreate): Promise<User> {
    this.calls.push('createUser')
    const caller = this.requireSession()
    if (!caller.is_admin) throw new ApiError(403, 'Admin only')

    const username = newUser.username.trim().toLowerCase()
    if (!username) throw new ApiError(422, 'Username must not be empty')
    if (!newUser.password) throw new ApiError(422, 'Password must not be empty')
    if (this.users.some((u) => u.username === username)) {
      throw new ApiError(409, 'Username already taken')
    }

    const created = fakeUser({
      username,
      password: newUser.password,
      is_admin: newUser.is_admin ?? false,
      kindle_email: kindleAddress(newUser.kindle_email),
    })
    this.users.push(created)
    return publicUser(created)
  }

  /**
   * Mirrors `library.delete_user`'s order: not found is 404, and only once
   * the user is known to exist does deleting your own account become a 409
   * rather than a 404 for someone else's id.
   */
  async deleteUser(id: number): Promise<void> {
    this.calls.push(`deleteUser:${id}`)
    const caller = this.requireSession()
    if (!caller.is_admin) throw new ApiError(403, 'Admin only')

    const user = this.users.find((u) => u.id === id)
    if (!user) throw new ApiError(404, 'User not found')
    if (user.id === caller.id) throw new ApiError(409, 'Cannot delete your own account')

    this.users.splice(this.users.indexOf(user), 1)
  }

  async listBooks(params: BookSearchParams = {}): Promise<BookList> {
    this.calls.push('listBooks')
    const caller = this.requireSession()
    let matches = this.books

    if (params.tagIds?.length) {
      for (const tagId of params.tagIds) this.requireVisibleTag(tagId, caller)
      const wanted = new Set(params.tagIds)
      matches = matches.filter((book) => book.tag_ids.some((id) => wanted.has(id)))
    }

    if (params.shelfId !== undefined) {
      this.requireVisibleShelf(params.shelfId, caller)
      matches = matches.filter((book) => book.shelf_id === params.shelfId)
    }

    if (params.q?.trim()) {
      const q = params.q.trim().toLowerCase()
      matches = matches.filter(
        (book) => book.title.toLowerCase().includes(q) || book.author.toLowerCase().includes(q)
      )
    }

    const items =
      params.sort === 'added'
        ? matches
        : [...matches].sort((a, b) => a.title.localeCompare(b.title))

    return { items, total: items.length }
  }

  /**
   * The extension check and the duplicate check mirror the server exactly — they need no test to
   * configure them. The fake hashes the bytes but cannot parse them, so `uploadMetadata` and
   * `uploadFailure` stand in for parsing the same way `kindleFailure` stands in for a delivery the
   * fake cannot produce.
   */
  async uploadBook(file: File): Promise<Book> {
    this.calls.push('uploadBook')
    this.requireSession()

    if (!file.name.toLowerCase().endsWith('.epub')) {
      throw new ApiError(415, 'Only .epub files are supported in this phase')
    }
    if (this.uploadFailure) {
      throw new ApiError(this.uploadFailure.status, this.uploadFailure.detail)
    }
    const hash = await sha256(file)
    const existing = this.books.find((book) => this.fileHashes.get(book.id) === hash)
    if (existing) {
      throw new ApiError(409, `"${existing.title}" is already in the library`, existing.id)
    }

    const created = fakeBook({
      title: file.name.replace(/\.epub$/i, ''),
      author: 'Unknown',
      ...this.uploadMetadata,
    })
    this.books.push(created)
    this.fileHashes.set(created.id, hash)
    return created
  }

  async listTags(): Promise<Tag[]> {
    this.calls.push('listTags')
    const caller = this.requireSession()
    const visible = this.tags.filter((tag) => tag.owner_id === null || tag.owner_id === caller.id)
    return [
      ...visible.filter((tag) => tag.owner_id === null),
      ...visible.filter((tag) => tag.owner_id !== null),
    ].map((tag) => this.tagFor(tag, caller))
  }

  /**
   * Whether the caller may mint shared vocabulary is checked before the name is looked at, as
   * `create_tag` does: the refusal does not depend on what they wanted to call it.
   */
  async createTag(tag: TagCreate, makeGlobal = false): Promise<Tag> {
    this.calls.push(makeGlobal ? 'createTag:global' : 'createTag')
    const caller = this.requireSession()

    if (makeGlobal && !caller.is_admin) {
      throw new ApiError(403, 'Only an admin can manage global tags')
    }

    const name = this.cleanTagName(tag.name)
    this.requireTagNameFree(name, caller, undefined, makeGlobal)

    const created: Tag = {
      id: nextTagId++,
      name,
      owner_id: makeGlobal ? null : caller.id,
      is_global: makeGlobal,
      book_count: 0,
      editable: true,
    }
    this.tags.push(created)
    return this.tagFor(created, caller)
  }

  async updateTag(id: number, patch: TagPatch): Promise<Tag> {
    this.calls.push(`updateTag:${id}`)
    const caller = this.requireSession()
    const tag = this.requireEditableTag(id, caller)

    const name = this.cleanTagName(patch.name)
    this.requireTagNameFree(name, caller, tag.id)
    tag.name = name
    return this.tagFor(tag, caller)
  }

  /** Clears the link rows too, so no book keeps an id pointing at a tag that is gone. */
  async deleteTag(id: number): Promise<void> {
    this.calls.push(`deleteTag:${id}`)
    const caller = this.requireSession()
    const tag = this.requireEditableTag(id, caller)

    for (const book of this.books) {
      book.tag_ids = book.tag_ids.filter((tagId) => tagId !== tag.id)
    }
    this.tags.splice(this.tags.indexOf(tag), 1)
  }

  /**
   * The caller's own first, in this array's order, then other readers' public ones — what
   * `library.list_shelves` returns, and what the shelves screen trusts rather than re-sorting.
   */
  async listShelves(): Promise<Shelf[]> {
    this.calls.push('listShelves')
    const caller = this.requireSession()
    const visible = this.shelves.filter(
      (shelf) => shelf.owner_id === caller.id || shelf.visibility === 'public'
    )
    return [
      ...visible.filter((shelf) => shelf.owner_id === caller.id),
      ...visible.filter((shelf) => shelf.owner_id !== caller.id),
    ].map((shelf) => this.withEditable(shelf, caller))
  }

  /** Appended: a new shelf lands at the end of the caller's order, not the top. */
  async createShelf(shelf: ShelfCreate): Promise<Shelf> {
    this.calls.push('createShelf')
    const caller = this.requireSession()

    const name = shelf.name.trim()
    if (!name) throw new ApiError(422, 'Shelf name must not be empty')
    this.requireNameFree(name, caller)

    const created: Shelf = {
      id: nextShelfId++,
      owner_id: caller.id,
      owner_username: caller.username,
      name,
      visibility: shelf.visibility ?? 'private',
      book_count: 0,
      editable: true,
    }
    this.shelves.push(created)
    return created
  }

  async updateShelf(id: number, patch: ShelfPatch): Promise<Shelf> {
    this.calls.push(`updateShelf:${id}`)
    const caller = this.requireSession()
    const shelf = this.requireOwnedShelf(id, caller)

    if (patch.name !== undefined) {
      const name = patch.name.trim()
      if (!name) throw new ApiError(422, 'Shelf name must not be empty')
      this.requireNameFree(name, caller, shelf.id)
      shelf.name = name
    }
    if (patch.visibility !== undefined) shelf.visibility = patch.visibility

    return shelf
  }

  /** The books stay in the library and become unshelved, which is a valid state. */
  async deleteShelf(id: number): Promise<void> {
    this.calls.push(`deleteShelf:${id}`)
    const caller = this.requireSession()
    const shelf = this.requireOwnedShelf(id, caller)

    for (const book of this.books) {
      if (book.shelf_id === shelf.id) book.shelf_id = null
    }
    this.shelves.splice(this.shelves.indexOf(shelf), 1)
  }

  /** The list must be exactly the caller's own shelves, each once. */
  async reorderShelves(shelfIds: number[]): Promise<Shelf[]> {
    this.calls.push('reorderShelves')
    const caller = this.requireSession()

    const mine = this.shelves.filter((shelf) => shelf.owner_id === caller.id)
    const wanted = [...shelfIds].sort((a, b) => a - b)
    const owned = mine.map((shelf) => shelf.id).sort((a, b) => a - b)
    if (wanted.length !== owned.length || wanted.some((id, i) => id !== owned[i])) {
      throw new ApiError(422, 'The list must contain exactly your own shelves, each once')
    }

    const byId = new Map(mine.map((shelf) => [shelf.id, shelf]))
    const reordered = shelfIds.map((id) => byId.get(id)).filter((shelf) => shelf !== undefined)
    const others = this.shelves.filter((shelf) => shelf.owner_id !== caller.id)
    this.shelves.splice(0, this.shelves.length, ...reordered, ...others)
    return this.listShelves()
  }

  coverUrl(id: number, version: string): string {
    return `/api/books/${id}/cover?v=${encodeURIComponent(version)}`
  }

  fileUrl(id: number): string {
    return `/api/books/${id}/file`
  }

  async getBook(id: number): Promise<Book> {
    this.calls.push(`getBook:${id}`)
    this.requireSession()
    return this.requireBook(id)
  }

  /**
   * Admin-only, and refused before the book is looked up — `require_admin` is a dependency on
   * the server, so a reader gets 403 even for an id that does not exist.
   */
  async updateBook(id: number, patch: BookPatch): Promise<Book> {
    this.calls.push(`updateBook:${id}`)
    const caller = this.requireSession()

    if (!caller.is_admin) throw new ApiError(403, 'Admin only')

    const book = this.requireBook(id)
    if (patch.title !== undefined) book.title = requiredText(patch.title)
    if (patch.author !== undefined) book.author = requiredText(patch.author)
    if ('year' in patch) book.year = plausibleYear(patch.year ?? null)
    if ('pages' in patch) book.pages = patch.pages ?? null
    if ('blurb' in patch) book.blurb = patch.blurb ?? null
    return book
  }

  /**
   * Admin-only and refused before the lookup, as `updateBook` is. Everyone's notes on the book go
   * with it, not only the caller's — `library.delete_book` clears the table for that book, and a
   * fake that kept the others would let a test pass on a rule the server does not have.
   */
  async deleteBook(id: number): Promise<void> {
    this.calls.push(`deleteBook:${id}`)
    const caller = this.requireSession()

    if (!caller.is_admin) throw new ApiError(403, 'Admin only')

    const book = this.requireBook(id)
    this.books.splice(this.books.indexOf(book), 1)
    for (let i = this.notes.length - 1; i >= 0; i--) {
      if (this.notes[i]?.book_id === id) this.notes.splice(i, 1)
    }
  }

  /**
   * Admin-only and refused before the book is looked up, as `updateBook` is — `require_admin`
   * is a dependency on the server. The server decides the picture is one by sniffing its first
   * bytes; the fake has none, so it trusts the file's declared type. Every write gives the book
   * a new cover version, because on the server every write stores a new file.
   */
  async setCover(bookId: number, file: File): Promise<Book> {
    this.calls.push(`setCover:${bookId}`)
    this.requireAdmin()
    const book = this.requireBook(bookId)
    if (!file.type.startsWith('image/')) {
      throw new ApiError(415, 'not a JPEG, PNG, GIF or WebP')
    }
    this.giveNewCover(book)
    return book
  }

  /**
   * Admin-only, refused before the lookup. The server refuses any link that is not a public
   * https address. The fake cannot resolve a hostname, so it checks only the half it can see —
   * the `https://` scheme — and leaves the private-network check to the backend tests.
   * `coverFailure` stands in for the refusals it cannot reach on its own.
   */
  async setCoverFromUrl(bookId: number, url: string): Promise<Book> {
    this.calls.push(`setCoverFromUrl:${bookId}`)
    this.requireAdmin()
    const book = this.requireBook(bookId)
    if (!url.startsWith('https://')) {
      throw new ApiError(422, 'a cover link must be an https address')
    }
    if (this.coverFailure !== null) throw new ApiError(422, this.coverFailure)
    this.giveNewCover(book)
    return book
  }

  /**
   * Admin-only, refused before the lookup. Drops the custom cover; the fake has no EPUB cover to
   * fall back to, so the cover version goes to null and `has_cover` goes false.
   */
  async clearCover(bookId: number): Promise<Book> {
    this.calls.push(`clearCover:${bookId}`)
    this.requireAdmin()
    const book = this.requireBook(bookId)
    book.cover_version = null
    book.has_cover = false
    return book
  }

  /**
   * Tags are written before the state row, the server's order, so a rejected tag leaves the
   * rating exactly as it was.
   */
  async setBookState(id: number, state: BookStateWrite): Promise<Book> {
    this.calls.push(`setBookState:${id}`)
    const caller = this.requireSession()
    const book = this.requireBook(id)

    if (state.tag_ids !== undefined) {
      for (const tagId of state.tag_ids) {
        const tag = this.requireVisibleTag(tagId, caller)
        if (tag.is_global && !caller.is_admin) {
          throw new ApiError(403, 'Only an admin can put a global tag on a book')
        }
      }
      const kept = caller.is_admin
        ? []
        : book.tag_ids.filter((tagId) => this.tags.find((tag) => tag.id === tagId)?.is_global)
      book.tag_ids = [...new Set([...kept, ...state.tag_ids])]
    }

    if ('shelf_id' in state) {
      if (state.shelf_id === null) {
        book.shelf_id = null
      } else if (state.shelf_id !== undefined) {
        const shelf = this.requireVisibleShelf(state.shelf_id, caller)
        if (shelf.owner_id !== caller.id) {
          throw new ApiError(403, 'You can only place books on your own shelves')
        }
        book.shelf_id = shelf.id
      }
    }

    if (state.rating !== undefined) book.rating = state.rating
    if (state.progress !== undefined) book.progress = state.progress
    // Left alone when the caller does not send it, exactly like the rating and the progress:
    // the reader writes progress on every pause, and that must not lose the reader's place.
    if (state.position !== undefined) book.position = state.position
    return book
  }

  /**
   * A missing mail configuration is refused before the book is looked up, as the endpoint does
   * it: an instance with no mail cannot send to anyone.
   */
  async sendToKindle(id: number): Promise<KindleDelivery> {
    this.calls.push(`sendToKindle:${id}`)
    const caller = this.requireSession()

    if (this.kindleSender === null) {
      throw new ApiError(503, 'Kindle delivery is not configured on this server')
    }

    const book = this.requireBook(id)
    if (!caller.kindle_email) {
      throw new ApiError(422, 'Set your Kindle address before sending')
    }
    if (this.kindleFailure !== null) throw new ApiError(502, this.kindleFailure)

    const attempted_at = new Date().toISOString()
    book.last_sent_at = attempted_at
    return { book_id: id, sent_to: caller.kindle_email, attempted_at }
  }

  /** Newest first, as the endpoint orders them. */
  async listNotes(bookId: number): Promise<Note[]> {
    this.calls.push(`listNotes:${bookId}`)
    const caller = this.requireSession()
    this.requireBook(bookId)
    return this.notes
      .filter((note) => note.book_id === bookId && note.user_id === caller.id)
      .map(publicNote)
      .reverse()
  }

  async createNote(bookId: number, draft: NoteDraft): Promise<Note> {
    this.calls.push(`createNote:${bookId}`)
    const caller = this.requireSession()
    this.requireBook(bookId)
    if (!draft.text.trim()) throw new ApiError(422, 'A note needs some text')

    const note = fakeNote({
      user_id: caller.id,
      book_id: bookId,
      text: draft.text,
      page: draft.page ?? null,
      created_at: new Date().toISOString(),
    })
    this.notes.push(note)
    return publicNote(note)
  }

  /**
   * Another reader's note is a 404, never a 403: "forbidden" would confirm it exists, and what
   * somebody wrote in the margin stays private from an admin too.
   */
  async deleteNote(noteId: number): Promise<void> {
    this.calls.push(`deleteNote:${noteId}`)
    const caller = this.requireSession()
    const index = this.notes.findIndex((note) => note.id === noteId && note.user_id === caller.id)
    if (index === -1) throw new ApiError(404, 'Note not found')
    this.notes.splice(index, 1)
  }

  /** Records a cover write on the book, with a version that no earlier write had. */
  private giveNewCover(book: FakeBook): void {
    this.coverWrites += 1
    book.cover_version = `fake-cover-write-${this.coverWrites}`
    book.has_cover = true
  }

  /** Refused before any lookup, because `require_admin` is a dependency on the server. */
  private requireAdmin(): FakeUser {
    const caller = this.requireSession()
    if (!caller.is_admin) throw new ApiError(403, 'Admin only')
    return caller
  }

  /**
   * Test-only: a save made somewhere else, as another tab would make it. Stores a new copy, so a
   * component still holding the old book sees nothing change.
   */
  changeElsewhere(id: number, patch: Partial<FakeBook>): FakeBook {
    const changed = { ...this.requireBook(id), ...patch }
    this.books.splice(
      this.books.findIndex((book) => book.id === id),
      1,
      changed
    )
    return changed
  }

  private requireBook(id: number): FakeBook {
    const book = this.books.find((b) => b.id === id)
    if (!book) throw new ApiError(404, 'Book not found')
    return book
  }

  /** Mirrors `visible_tag`: 404, not an empty result, for a tag the caller cannot see. */
  private requireVisibleTag(tagId: number, caller: FakeUser): Tag {
    const tag = this.tags.find((t) => t.id === tagId)
    if (!tag || (tag.owner_id !== null && tag.owner_id !== caller.id)) {
      throw new ApiError(404, 'Tag not found')
    }
    return tag
  }

  /** Mirrors `_visible_shelf`: 404, not an empty result, for a shelf the caller cannot see. */
  private requireVisibleShelf(shelfId: number, caller: FakeUser): Shelf {
    const shelf = this.shelves.find((s) => s.id === shelfId)
    if (!shelf || (shelf.owner_id !== caller.id && shelf.visibility !== 'public')) {
      throw new ApiError(404, 'Shelf not found')
    }
    return shelf
  }

  /**
   * Mirrors `owned_shelf`, and the two-step answer matters: a shelf the caller cannot see at
   * all is a 404, so ids cannot be walked to find other people's private shelves, while one
   * they *can* see and do not own is an honest 403.
   */
  private requireOwnedShelf(shelfId: number, caller: FakeUser): Shelf {
    const shelf = this.requireVisibleShelf(shelfId, caller)
    if (shelf.owner_id !== caller.id) {
      throw new ApiError(403, 'This shelf belongs to someone else')
    }
    return shelf
  }

  /** Mirrors `_assert_name_free`. */
  /** Mirrors `library.clean_tag_name`. */
  private cleanTagName(raw: string): string {
    const name = raw.trim()
    if (!name) throw new ApiError(422, 'Tag name must not be empty')
    if (/\s/.test(name)) {
      throw new ApiError(422, "Tag names cannot contain spaces. Use a hyphen, like 'lent-out'.")
    }
    return name
  }

  /**
   * Mirrors `_assert_tag_name_free`, including the rule a schema alone would not give: a
   * personal tag may not shadow a global one, because two rows reading the same in one sidebar
   * is a bug from the reader's side.
   */
  private requireTagNameFree(
    name: string,
    caller: FakeUser,
    exceptId?: number,
    isGlobal = false
  ): void {
    const clashesWithGlobal = this.tags.some(
      (tag) => tag.owner_id === null && tag.id !== exceptId && foldName(tag.name) === foldName(name)
    )
    if (clashesWithGlobal) throw new ApiError(409, 'A global tag already uses that name')
    if (isGlobal) return

    const taken = this.tags.some(
      (tag) =>
        tag.owner_id === caller.id && tag.id !== exceptId && foldName(tag.name) === foldName(name)
    )
    if (taken) throw new ApiError(409, 'You already have a tag with that name')
  }

  /**
   * A tag the caller cannot see is a 404 and a global one they may not touch is a 403 — the
   * same two-step answer the shelf endpoints give, and for the same reason: ids must not be
   * walkable to find other people's private tags.
   */
  private requireEditableTag(tagId: number, caller: FakeUser): Tag {
    const tag = this.requireVisibleTag(tagId, caller)
    if (tag.owner_id === null && !caller.is_admin) {
      throw new ApiError(403, 'Only an admin can manage global tags')
    }
    return tag
  }

  /**
   * `editable` and `book_count` are answers the server works out per request, not stored
   * columns.
   */
  private tagFor(tag: Tag, caller: FakeUser): Tag {
    return {
      ...tag,
      editable: tag.owner_id === null ? caller.is_admin : tag.owner_id === caller.id,
      book_count: this.books.filter((book) => book.tag_ids.includes(tag.id)).length,
    }
  }

  private requireNameFree(name: string, caller: FakeUser, exceptId?: number): void {
    const taken = this.shelves.some(
      (shelf) =>
        shelf.owner_id === caller.id &&
        shelf.id !== exceptId &&
        foldName(shelf.name) === foldName(name)
    )
    if (taken) throw new ApiError(409, 'You already have a shelf with that name')
  }

  /** `editable` is the server's answer to "may this caller change it", not a stored column. */
  private withEditable(shelf: Shelf, caller: FakeUser): Shelf {
    return { ...shelf, editable: shelf.owner_id === caller.id }
  }

  private requireSession(): FakeUser {
    const user = this.users.find((u) => u.id === this.signedInId)
    if (!user) this.refuse401('Not authenticated')
    return user
  }

  /** Reports the 401 the way the HTTP client does, then throws it. */
  private refuse401(detail: string): never {
    this.handler?.()
    throw new ApiError(401, detail)
  }
}

/** Drops the fake's own password field, which no endpoint ever returns. */
/**
 * When two tag or shelf names count as the same one — the server's `fold_name`.
 *
 * NFC first, because "é" reaches here as one character or as an "e" and a combining accent
 * depending on the device it was typed on. The server folds with Python's `casefold` and this
 * uses `toLowerCase`, which agree on every alphabet but disagree on a few single characters —
 * "Straße" and "STRASSE" are one name to the server and two here. Close enough for a double,
 * and named so the next person knows the edge exists.
 */
function foldName(name: string): string {
  return name.normalize('NFC').toLowerCase()
}

function publicUser(user: FakeUser): User {
  const { password: _password, ...rest } = user
  return rest
}

/** Drops `user_id`, which `NoteRead` does not carry — every note read is the caller's own. */
function publicNote(note: FakeNote): Note {
  const { user_id: _userId, ...rest } = note
  return rest
}
