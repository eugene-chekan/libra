/** What a failed request throws. */
export class ApiError extends Error {
  /** The HTTP status the server answered with, or 0 when the request never reached it. */
  readonly status: number
  /** The book the refusal is about, when the server names one: the copy a duplicate upload hit. */
  readonly bookId: number | null

  constructor(status: number, message: string, bookId: number | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.bookId = bookId
  }
}

/** True when the request was refused because there is no valid session. */
export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401
}

/** What to say for a 429 that carries no sentence of its own, such as Cloudflare's page. */
export const TOO_MANY_REQUESTS = 'Too many attempts. Wait a moment and try again.'

/** The sentence to show a reader when a request failed. */
export function messageFor(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 0) return 'Could not reach the server.'
    if (error.status === 403) return 'You are not allowed to do that.'
    if (error.status === 404) return 'That is no longer there.'
    return error.message
  }
  return 'Something went wrong.'
}

/** The sentence and the named book of a FastAPI error body, or what to say when it has none. */
async function readBody(response: Response): Promise<{ detail: string; bookId: number | null }> {
  let detail: string | null = null
  let bookId: number | null = null
  try {
    const body: unknown = await response.json()
    if (body && typeof body === 'object') {
      const fields = body as { detail?: unknown; book_id?: unknown }
      if (typeof fields.detail === 'string') detail = fields.detail
      if (typeof fields.book_id === 'number') bookId = fields.book_id
    }
  } catch {
    // Not JSON.
  }
  if (detail === null) {
    if (response.status === 429) detail = TOO_MANY_REQUESTS
    else if (response.status >= 500)
      detail = 'The server ran into a problem. Try again in a moment.'
    else detail = `Request failed (${response.status}).`
  }
  return { detail, bookId }
}

/**
 * The error for a response that was not OK, already written to the console.
 *
 * @param request What was asked, such as `GET /api/books`, for the console line.
 */
export async function responseFailure(request: string, response: Response): Promise<ApiError> {
  const { detail, bookId } = await readBody(response)
  const error = new ApiError(response.status, detail, bookId)
  logFailure(request, error)
  return error
}

/** The error for a request that never reached the server, already written to the console. */
export function networkFailure(request: string): ApiError {
  const error = new ApiError(0, 'Could not reach the server.')
  logFailure(request, error)
  return error
}

/**
 * A network failure or a server fault is an error; any other refusal is a warning. A 401 is not
 * logged: the first request of every visit before signing in gets one.
 */
function logFailure(request: string, error: ApiError): void {
  if (error.status === 401) return
  if (error.status === 0 || error.status >= 500) {
    console.error(`libra: ${request} failed (${error.status}): ${error.message}`)
  } else {
    console.warn(`libra: ${request} was refused (${error.status}): ${error.message}`)
  }
}
