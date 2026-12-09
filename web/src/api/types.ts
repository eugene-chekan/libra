/** The shapes the server sends and accepts. */

/** A user as anyone may see them. */
export interface User {
  id: number
  username: string
  is_admin: boolean
  kindle_email: string | null
  created_at: string
}

/** The signed-in user, from `GET /api/auth/me`. */
export interface CurrentUser extends User {
  kindle_sender: string | null
}

/** A change to a user, for `PATCH /api/users/{id}`. */
export interface UserPatch {
  password?: string
  kindle_email?: string | null
  is_admin?: boolean
}

/** `POST /api/users`. */
export interface UserCreate {
  username: string
  password: string
  is_admin?: boolean
  kindle_email?: string | null
}

/** A book as one reader sees it, from `GET /api/books` and `GET /api/books/{id}`. */
export interface Book {
  id: number
  title: string
  author: string
  /** `epub` today. */
  format: string
  /** Null when the file never declared one. */
  year: number | null
  /** The description. */
  blurb: string | null
  /** Page count. */
  pages: number | null
  /** Whether `GET /books/{id}/cover` will answer with an image. */
  has_cover: boolean
  /** Which picture the cover is, or null for none. It changes whenever the picture does. */
  cover_version: string | null
  tag_ids: number[]
  /** The shelf this reader put it on, or null for none. */
  shelf_id: number | null
  /** 0 when unrated. */
  rating: number
  /** 0 to 1. */
  progress: number
  /**
   * Exactly where this reader stopped, in the reading client's own terms — for EPUB, an
   * epub.js CFI. `progress` says how far through the book that is; this says where. A
   * percentage cannot be turned back into a place, so both are kept. Null until first read,
   * and for anything read before positions were stored.
   */
  position: string | null
  /** When this reader last emailed it to their Kindle. */
  last_sent_at: string | null
}

/** A change to the shared catalog, for `PATCH /api/books/{id}`. */
export interface BookPatch {
  title?: string
  author?: string
  year?: number | null
  pages?: number | null
  blurb?: string | null
}

/** The reader's own state, for `PUT /api/books/{id}/state`. */
export interface BookStateWrite {
  /** Omit to leave the rating as it is. Send 0 to clear it. */
  rating?: number
  /** Omit to leave progress as it is. Send 0 to rewind the book. */
  progress?: number
  /** Omit to leave the reader's place as it is. */
  position?: string | null
  shelf_id?: number | null
  /** Replaces this reader's personal tags on the book. */
  tag_ids?: number[]
}

/** One note or highlight, from `GET /api/books/{id}/notes`. */
export interface Note {
  id: number
  book_id: number
  text: string
  /** Optional: a reflowable EPUB has no pages to cite. */
  page: number | null
  created_at: string
}

/** The writable half of a note, for `POST /api/books/{id}/notes`. */
export interface NoteDraft {
  text: string
  page?: number | null
}

/** What `POST /api/books/{id}/send-to-kindle` reports back. */
export interface KindleDelivery {
  book_id: number
  sent_to: string
  attempted_at: string
}

/** `GET /api/books`. */
export interface BookList {
  items: Book[]
  total: number
}

export type BookSort = 'title' | 'added'

/** `GET /api/books`'s query parameters, already merged into one filter set. */
export interface BookSearchParams {
  q?: string
  tagIds?: number[]
  shelfId?: number
  sort?: BookSort
}

/** A label on a book, from `GET /api/tags`. */
export interface Tag {
  id: number
  name: string
  owner_id: number | null
  is_global: boolean
  /** How many books carry it. */
  book_count: number
  /**
   * True when the caller may rename or delete it: their own tag always, a global one only for
   * an admin.
   */
  editable: boolean
}

/** `POST /api/tags`. */
export interface TagCreate {
  name: string
}

/** A change to a tag, for `PATCH /api/tags/{id}`. */
export interface TagPatch {
  name: string
}

/** `GET /api/shelves`. */
export interface Shelf {
  id: number
  owner_id: number
  /** Whose shelf this is, by name. */
  owner_username: string
  name: string
  /** `public` means every reader can see it. */
  visibility: ShelfVisibility
  /** How many books are on it, as this caller sees it. */
  book_count: number
  /** True when the caller may modify it, which is also how "mine" is told from "shared". */
  editable: boolean
}

export type ShelfVisibility = 'private' | 'public'

/** The body of `POST /api/shelves`. */
export interface ShelfCreate {
  name: string
  visibility?: ShelfVisibility
}

/** A change to a shelf, for `PATCH /api/shelves/{id}`. */
export interface ShelfPatch {
  name?: string
  visibility?: ShelfVisibility
}

export type MessageRole = 'user' | 'librarian'

/** A book the librarian pointed to in a reply. */
/** One passage the librarian quotes: the book it is from, its chapter, and its start. */
export interface Citation {
  book_id: number
  title: string
  chapter_title?: string | null
  /** The passage's spine item, counting from zero; missing in a reply stored before it was kept. */
  spine_index?: number
  excerpt?: string
}

/** One turn in a conversation with the librarian, from `GET /api/conversations/mine`. */
export interface LibrarianMessage {
  id: number
  role: MessageRole
  content: string
  created_at: string
  /** `citation` is the shape of a reply stored before the list; read it with `citationsOf`. */
  meta: { citations?: Citation[]; citation?: Citation; tool_call?: { summary: string } }
}

/** One of the reader's conversations with the librarian; "New chat" starts the next. */
export interface Conversation {
  id: number
  messages: LibrarianMessage[]
}

/** `GET /health` — what this instance is, for the footer and for anyone asking. */
export interface Health {
  status: string
  version: string
  /** The commit this build came from, when whoever built it said so. */
  build?: string
}

/** A file in the library directory that no book row points at. */
export interface OrphanFile {
  name: string
  size_bytes: number
  modified_at: string
}

/** A book whose file is not where its row says it is. */
export interface MissingFile {
  id: number
  title: string
  file_path: string
}

/** `GET /api/maintenance` — what this installation holds, and what has come loose from it. */
export interface MaintenanceReport {
  books: number
  users: number
  shelves: number
  tags: number
  notes: number
  library_bytes: number
  expired_sessions: number
  orphan_files: OrphanFile[]
  missing_files: MissingFile[]
}

/** The instance settings an admin changes, from `GET /api/settings`. The key shows only if set. */
export interface InstanceSettings {
  librarian_enabled: boolean
  llm_model: string
  llm_api_key_set: boolean
  librarian_passages: number
  librarian_method: LibrarianMethod
}

/** What `PATCH /api/settings` takes. A field left out stays; `llm_api_key: null` removes the key. */
export interface InstanceSettingsPatch {
  librarian_enabled?: boolean
  llm_model?: string
  llm_api_key?: string | null
  librarian_passages?: number
  librarian_method?: LibrarianMethod
}

/** The search methods the librarian can use; the server refuses any other. */
export const LIBRARIAN_METHODS = ['bm25+dense', 'bm25', 'dense', 'dense+descriptors'] as const

/** The methods that ask the LLM about each question, so the server offers them only with a key. */
export const LLM_METHODS: readonly LibrarianMethod[] = ['dense+descriptors']

export type LibrarianMethod = (typeof LIBRARIAN_METHODS)[number]

/** The most passages a reply may show; the server refuses more. */
export const MAX_PASSAGES = 10

/** Where the librarian stands; `ready` means every book is indexed. */
export type LibrarianState =
  'off' | 'no_llm' | 'downloading' | 'model_failed' | 'indexing' | 'ready'

/** `GET /api/librarian/status`: what every reader may know. */
export interface LibrarianStatus {
  state: LibrarianState
  books: number
  indexed: number
  failed: number
  pending: number
  /** The methods a reader may pick now. */
  methods: LibrarianMethod[]
  /** The admin's choice, used when a reader picks none. */
  default_method: LibrarianMethod
}

/** A book the librarian could not index, and why. */
export interface IndexFailure {
  book_id: number
  title: string
  reason: string
  failed_at: string
}

/** `GET /api/settings/librarian`: the status, plus what only an admin sees. */
export interface LibrarianProgress extends LibrarianStatus {
  current_book: string | null
  model_error: string | null
  failures: IndexFailure[]
}

/** The six search methods of the experiment, in the protocol's order. */
export const EXPERIMENT_METHODS = [
  'bm25',
  'dense',
  'bm25+dense',
  'descriptors',
  'dense+descriptors',
  'all',
] as const

export type ExperimentMethod = (typeof EXPERIMENT_METHODS)[number]

/** The most passages a search may show for each method; the server refuses more. */
export const MAX_EXPERIMENT_PASSAGES = 20

/** One test book of the experiment, and how far it is in this library. */
export interface ExperimentBook {
  file: string
  title: string
  author: string
  genre: string
  book_id: number | null
  indexed: boolean
  descriptors: boolean
}

/** The fixed settings of the experiment and of the run the page shows. */
export interface ExperimentProtocol {
  protocol: string
  run: string
  run_date: string
  git_commit: string
  chunker_version: number
  embedding_model: string
  descriptor_model: string
  prompt_version: string
  chunk_descriptors: number
  question_descriptors: number
  depth: number
  rrf_k: number
  k_values: number[]
  mrr_k: number
  resamples: number
  seed: number
  confidence: number
  alpha: number
  chunk_prompt: string
  question_prompt: string
}

export interface ExperimentSummaryRow {
  method: string
  set: string
  genre: string
  questions: number
  recall_5: number
  recall_10: number
  mrr_10: number
}

/** One hypothesis test; `p_holm` is null outside the main family. */
export interface ExperimentTest {
  name: string
  family: string
  comparison: string
  questions: number
  difference: number
  low: number
  high: number
  p: number
  p_holm: number | null
}

/** recall@10 of one method in one genre, with its 95% interval. */
export interface ExperimentRecall {
  method: string
  genre: string
  questions: number
  recall: number
  low: number
  high: number
}

/** recall@k of one method over one question set; `values[0]` is k = 1. */
export interface ExperimentCurve {
  method: string
  set: string
  values: number[]
}

/** What live search can use now. */
export interface ExperimentSearchState {
  librarian_on: boolean
  llm_connected: boolean
  model_loaded: boolean
  books_found: number
  books_indexed: number
  books_described: number
}

/** `GET /api/experiment`. Without the saved files, `available` is false and `problem` says why. */
export interface ExperimentOverview {
  available: boolean
  problem: string | null
  methods: string[]
  text_methods: string[]
  protocol: ExperimentProtocol | null
  books: ExperimentBook[]
  summary: ExperimentSummaryRow[]
  tests: ExperimentTest[]
  recall: ExperimentRecall[]
  curves: ExperimentCurve[]
  search: ExperimentSearchState
}

/** One question the run used. */
export interface ExperimentQuestion {
  id: string
  set: string
  genre: string
  kind: string
  text: string
  title: string
}

/** A typed question, or one of the run's by its id. */
export interface ExperimentSearchRequest {
  question?: string
  question_id?: string
  methods?: ExperimentMethod[]
  count?: number
}

export interface ExperimentPassage {
  rank: number | null
  chunk_id: number
  book_id: number
  title: string
  author: string | null
  chapter_title: string | null
  excerpt: string
  source: boolean
}

/** What one method found, and where it put the source chunk: now, and in the run. */
export interface ExperimentMethodResult {
  method: string
  passages: ExperimentPassage[]
  source_rank: number | null
  run_rank: number | null
  error: string | null
}

export interface ExperimentSearchResult {
  question: string
  question_id: string | null
  source: ExperimentPassage | null
  descriptors: string[] | null
  descriptors_note: string | null
  results: ExperimentMethodResult[]
}
