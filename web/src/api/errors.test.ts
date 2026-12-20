import { describe, expect, it, vi } from 'vitest'

import { responseFailure, TOO_MANY_REQUESTS } from './errors'

describe('responseFailure', () => {
  it('uses the server sentence when the body has one', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    const response = new Response(JSON.stringify({ detail: 'Try again in 15 minutes.' }), {
      status: 429,
    })

    expect((await responseFailure('POST /api/auth/login', response)).message).toBe(
      'Try again in 15 minutes.'
    )
  })

  it('says to wait when a proxy refuses with an HTML 429', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    const response = new Response('<html>rate limited</html>', { status: 429 })

    const error = await responseFailure('POST /api/auth/login', response)

    expect(error.status).toBe(429)
    expect(error.message).toBe(TOO_MANY_REQUESTS)
  })
})
