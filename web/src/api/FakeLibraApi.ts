import { latestYear, MIN_YEAR } from '../book/BookFields'
import { checkKindleEmail } from '../widgets/KindleEmailModal'
import { ApiError } from './errors'
import type { LibraApi } from './LibraApi'
import type {
  Book,
  BookList,
  BookPatch,
  BookSearchParams,
  BookStateWrite,
  CurrentUser,
  EmailTest,
  EventPage,
  Health,
  InstanceSettings,
  EmailProvider,
  KindleDelivery,
  LibraEvent,
  MaintenanceReport,
  MailSource,
  MissingFile,
  Note,
  NoteDraft,
  ReadingNumbers,
  SettingsPatch,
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

/** Failed sign-ins from one address before the server refuses more: `MAX_FAILURES_PER_ADDRESS`. */
export const LOGIN_FAILURE_LIMIT = 10
/** The server's refusal once the limit is reached, for the full 15-minute wait. */
export const TOO_MANY_SIGN_INS = 'Too many failed sign-ins. Try again in 15 minutes.'

/** How many events the server sends at once: `PAGE_SIZE` in `app/events.py`. */
export const EVENTS_PAGE_SIZE = 50

/** The server's refusals of a new password for your own account. */
export const CURRENT_PASSWORD_MISSING = 'Enter your current password.'
export const CURRENT_PASSWORD_WRONG = 'The current password is wrong.'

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

/** Builds an event for a test; a later one has a higher id, as on the server. */
export function fakeEvent(overrides: Partial<LibraEvent> = {}): LibraEvent {
  return {
    id: nextId++,
    kind: 'sign_in',
    actor: 'eugene',
    subject: null,
    created_at: '2026-12-20T10:00:00Z',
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
  /**
   * `LIBRA_SMTP_FROM`, or null when the environment sets none. When it is set, `LIBRA_SMTP_HOST`
   * is too, unless `environmentSmtp` says otherwise, so a sender alone is a working account.
   */
  kindleSender?: string | null
  /** The other mail variables, `LIBRA_SMTP_*`, `LIBRA_EMAIL_PROVIDER` and `LIBRA_RESEND_*`. */
  environmentMail?: Partial<FakeEnvironmentMail>
  /** The stored settings; a key left out has the server's default. */
  settings?: Partial<FakeStoredSettings>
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
  /** The events log. Stated rather than recorded: the other calls add nothing to it. */
  events?: LibraEvent[]
  /** How many sessions have expired. The fake keeps no session table to count. */
  expiredSessions?: number
  /** Books whose file is gone. Stated rather than derived: the client's `Book` has no path. */
  missingFiles?: MissingFile[]
  /** What a vacuum would give back. The fake has no file to shrink. */
  reclaimableBytes?: number
  /** What the mail server does with the next send, a book or a test email. */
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
}

/** The settings as the server stores them: the secrets themselves, which it never sends back. */
export interface FakeStoredSettings {
  librarian_enabled: boolean
  llm_model: string
  llm_api_key: string | null
  smtp_host: string | null
  smtp_port: number | null
  smtp_username: string | null
  smtp_password: string | null
  smtp_from: string | null
  smtp_starttls: boolean | null
  email_provider: EmailProvider | null
  resend_api_key: string | null
  resend_from: string | null
}

/** The mail variables but `LIBRA_SMTP_FROM`; null is a variable not set. */
export interface FakeEnvironmentMail {
  host: string | null
  port: number | null
  username: string | null
  password: string | null
  starttls: boolean | null
  provider: EmailProvider | null
  resendApiKey: string | null
  resendFrom: string | null
}

/** What the server's `Settings` falls back to for a port or STARTTLS that nothing sets. */
const SMTP_DEFAULT_PORT = 587
const SMTP_DEFAULT_STARTTLS = true
const DEFAULT_PROVIDER: EmailProvider = 'smtp'

/** One mail field in use, and where it comes from. */
interface MailField<T> {
  value: T
  source: MailSource | null
}

/** The server's rule for one field: the stored value, else the environment's, else the default. */
function pickMail<T>(stored: T | null, env: T | null, fallback: T): MailField<T> {
  if (stored !== null) return { value: stored, source: 'settings' }
  if (env !== null && env !== '') return { value: env, source: 'environment' }
  return { value: fallback, source: null }
}

/** The server's `instance_settings.DEFAULTS`. */
const DEFAULT_SETTINGS: FakeStoredSettings = {
  librarian_enabled: false,
  llm_model: 'deepseek-v4-pro',
  llm_api_key: null,
  smtp_host: null,
  smtp_port: null,
  smtp_username: null,
  smtp_password: null,
  smtp_from: null,
  smtp_starttls: null,
  email_provider: null,
  resend_api_key: null,
  resend_from: null,
}

/** Trimmed, and empty means not set: the server's rule for the mail server and the username. */
function optionalText(value: string | null): string | null {
  return value?.trim() || null
}

/**
 * The server's checks on a whole set of settings, in its field order. Each reason is pydantic's
 * sentence, so a refusal reads the same as from the real server.
 */
function settingsRefusals(next: FakeStoredSettings): string[] {
  const reasons: string[] = []
  if (next.llm_model.length < 1) reasons.push('llm_model (String should have at least 1 character)')
  const port = next.smtp_port
  if (port !== null && !Number.isInteger(port)) {
    reasons.push('smtp_port (Input should be a valid integer)')
  } else if (port !== null && port < 1) {
    reasons.push('smtp_port (Input should be greater than or equal to 1)')
  } else if (port !== null && port > 65535) {
    reasons.push('smtp_port (Input should be less than or equal to 65535)')
  }
  if (next.smtp_from !== null && checkKindleEmail(next.smtp_from) !== null) {
    reasons.push('smtp_from (is not an e-mail address)')
  }
  if (next.email_provider !== null && !['smtp', 'resend'].includes(next.email_provider)) {
    reasons.push("email_provider (Input should be 'smtp' or 'resend')")
  }
  if (next.resend_from !== null && checkKindleEmail(next.resend_from) !== null) {
    reasons.push('resend_from (is not an e-mail address)')
  }
  return reasons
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
  private failedLogins = 0

  readonly users: FakeUser[]
  /** The environment's mail account, by its sender; see `FakeOptions.kindleSender`. */
  private readonly environmentSender: string | null
  private readonly environmentMail: FakeEnvironmentMail
  /** Settable mid-test, as an admin on another tab would change them. */
  settings: FakeStoredSettings
  /** Every test email the mail server took, in order. */
  readonly testEmails: { to: string; from: string }[] = []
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
  private readonly events: LibraEvent[]
  private coverWrites = 0
  /** Each uploaded book's file hash, as the server keeps `sha256` in `book_metadata`. */
  private readonly fileHashes = new Map<number, string>()
  /** Settable mid-test, so each upload in a test can "parse" to something different. */
  uploadMetadata: Partial<FakeBook> | null
  /** Settable mid-test, for the one upload that should fail. */
  uploadFailure: { status: number; detail: string } | null

  /** Every call this fake has answered, in order. */
  readonly calls: string[] = []

  constructor({
    users = [],
    signedInAs = null,
    kindleSender = null,
    environmentMail = {},
    settings = {},
    books = [],
    tags = [],
    shelves = [],
    notes = [],
    health = { status: 'ok', version: '1.2.3' },
    libraryFiles = [],
    events = [],
    expiredSessions = 0,
    missingFiles = [],
    reclaimableBytes = 0,
    kindleFailure = null,
    coverFailure = null,
    uploadMetadata = null,
    uploadFailure = null,
  }: FakeOptions = {}) {
    this.users = users
    this.signedInId = signedInAs?.id ?? null
    this.environmentSender = kindleSender
    this.environmentMail = {
      host: kindleSender !== null ? 'smtp.environment.example' : null,
      port: null,
      username: null,
      password: null,
      starttls: null,
      provider: null,
      resendApiKey: null,
      resendFrom: null,
      ...environmentMail,
    }
    this.settings = { ...DEFAULT_SETTINGS, ...settings }
    this.books = books
    this.tags = tags
    this.shelves = shelves
    this.notes = notes
    this.healthReport = health
    this.libraryFiles = libraryFiles
    this.events = events
    this.expiredSessions = expiredSessions
    this.missingFiles = missingFiles
    this.reclaimableBytes = reclaimableBytes
    this.kindleFailure = kindleFailure
    this.coverFailure = coverFailure
    this.uploadMetadata = uploadMetadata
    this.uploadFailure = uploadFailure
  }

  /** Answers signed out as well as signed in, as the real one does. */
  async health(): Promise<Health> {
    this.calls.push('health')
    return this.healthReport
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

  async listEvents(before: number | null = null): Promise<EventPage> {
    this.calls.push(before === null ? 'listEvents' : `listEvents:${before}`)
    this.requireAdmin()
    const found = this.events
      .filter((event) => before === null || event.id < before)
      .sort((a, b) => b.id - a.id)
    const items = found.slice(0, EVENTS_PAGE_SIZE)
    return {
      items,
      next_before: found.length > EVENTS_PAGE_SIZE ? (items.at(-1)?.id ?? null) : null,
    }
  }

  async getSettings(): Promise<InstanceSettings> {
    this.calls.push('getSettings')
    this.requireAdmin()
    return this.readSettings()
  }

  /** All or nothing, as the server does it: one refused value stores none of the others. */
  async updateSettings(patch: SettingsPatch): Promise<InstanceSettings> {
    this.calls.push('updateSettings')
    this.requireAdmin()

    const next: FakeStoredSettings = { ...this.settings, ...patch }
    next.smtp_host = optionalText(next.smtp_host)
    next.smtp_username = optionalText(next.smtp_username)
    next.smtp_from = optionalText(next.smtp_from)
    next.resend_from = optionalText(next.resend_from)
    next.llm_api_key = next.llm_api_key || null
    next.smtp_password = next.smtp_password || null
    next.resend_api_key = next.resend_api_key || null

    const reasons = settingsRefusals(next)
    if (reasons.length > 0) throw new ApiError(422, `refused value for: ${reasons.join(', ')}`)
    this.settings = next
    return this.readSettings()
  }

  /** The address is checked before the account, as the request body is checked first. */
  async sendTestEmail(to: string): Promise<EmailTest> {
    this.calls.push('sendTestEmail')
    this.requireAdmin()

    const address = to.trim()
    if (!address || checkKindleEmail(address) !== null) throw new ApiError(422, FIELD_CHECK_FAILED)
    const sender = this.mailSender()
    if (sender === null) throw new ApiError(503, 'No mail account is set on this server')
    if (this.kindleFailure !== null) throw new ApiError(502, this.kindleFailure)

    this.testEmails.push({ to: address, from: sender })
    return { sent_to: address, attempted_at: new Date().toISOString() }
  }

  setOnUnauthorized(handler: (() => void) | null): void {
    this.handler = handler
  }

  /** One message for a wrong name and a wrong password, as the server does it. */
  async login(username: string, password: string): Promise<User> {
    this.calls.push('login')
    if (this.failedLogins >= LOGIN_FAILURE_LIMIT) throw new ApiError(429, TOO_MANY_SIGN_INS)
    const user = this.users.find((u) => u.username === username && u.password === password)
    if (!user) {
      this.failedLogins += 1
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
    return { ...publicUser(user), kindle_sender: this.mailSender() }
  }

  /** The fake's books carry one reader's progress, so every book counts as the caller's. */
  async readingNumbers(): Promise<ReadingNumbers> {
    this.calls.push('readingNumbers')
    const user = this.requireSession()
    return {
      finished: this.books.filter((book) => book.progress >= 1).length,
      reading: this.books.filter((book) => book.progress > 0 && book.progress < 1).length,
      notes: this.notes.filter((note) => note.user_id === user.id).length,
    }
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
      if (user.id === caller.id) this.requireCurrentPassword(user, patch.current_password)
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

    if (this.mailSender() === null) {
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

  /** Each mail field in use, as the server picks it: saved here, else the environment's. */
  private mailFields() {
    const stored = this.settings
    const env = this.environmentMail
    return {
      smtp_host: pickMail(stored.smtp_host, env.host, null),
      smtp_port: pickMail(stored.smtp_port, env.port, SMTP_DEFAULT_PORT),
      smtp_username: pickMail(stored.smtp_username, env.username, null),
      smtp_password: pickMail(stored.smtp_password, env.password, null),
      smtp_from: pickMail(stored.smtp_from, this.environmentSender, null),
      smtp_starttls: pickMail(stored.smtp_starttls, env.starttls, SMTP_DEFAULT_STARTTLS),
      email_provider: pickMail(stored.email_provider, env.provider, DEFAULT_PROVIDER),
      resend_api_key: pickMail(stored.resend_api_key, env.resendApiKey, null),
      resend_from: pickMail(stored.resend_from, env.resendFrom, null),
    }
  }

  /** The sender of the account in use, or null when the chosen provider lacks what it needs. */
  private mailSender(): string | null {
    const fields = this.mailFields()
    if (fields.email_provider.value === 'resend') {
      return fields.resend_api_key.value && fields.resend_from.value
        ? fields.resend_from.value
        : null
    }
    return fields.smtp_host.value && fields.smtp_from.value ? fields.smtp_from.value : null
  }

  private readSettings(): InstanceSettings {
    const fields = this.mailFields()
    return {
      librarian_enabled: this.settings.librarian_enabled,
      llm_model: this.settings.llm_model,
      llm_api_key_set: this.settings.llm_api_key !== null,
      smtp_host: fields.smtp_host.value,
      smtp_port: fields.smtp_port.value,
      smtp_username: fields.smtp_username.value,
      smtp_password_set: Boolean(fields.smtp_password.value),
      smtp_from: fields.smtp_from.value,
      smtp_starttls: fields.smtp_starttls.value,
      email_provider: fields.email_provider.value,
      resend_api_key_set: Boolean(fields.resend_api_key.value),
      resend_from: fields.resend_from.value,
      mail_sources: {
        smtp_host: fields.smtp_host.source,
        smtp_port: fields.smtp_port.source,
        smtp_username: fields.smtp_username.source,
        smtp_password: fields.smtp_password.source,
        smtp_from: fields.smtp_from.source,
        smtp_starttls: fields.smtp_starttls.source,
        email_provider: fields.email_provider.source,
        resend_api_key: fields.resend_api_key.source,
        resend_from: fields.resend_from.source,
      },
      mail_configured: this.mailSender() !== null,
    }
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

  /** Wrong guesses count towards the sign-in limit, as on the server. */
  private requireCurrentPassword(user: FakeUser, given: string | undefined): void {
    if (!given) throw new ApiError(422, CURRENT_PASSWORD_MISSING)
    if (this.failedLogins >= LOGIN_FAILURE_LIMIT) throw new ApiError(429, TOO_MANY_SIGN_INS)
    if (given !== user.password) {
      this.failedLogins += 1
      throw new ApiError(422, CURRENT_PASSWORD_WRONG)
    }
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
