import { describe, expect, it } from 'vitest'

import { ADMIN_HEADING, guideFor, USER_GUIDE } from './userGuide'

describe('guideFor', () => {
  it('gives an admin the whole guide', () => {
    expect(guideFor(true)).toBe(USER_GUIDE)
  })

  it('drops the admin part for a reader, and only that part', () => {
    const text = `# Guide\n\n## Reading\n\nturn pages\n\n${ADMIN_HEADING}\n\nusers\n\n### Users\n\nadd one\n\n## Later\n\nmore\n`

    expect(guideFor(false, text)).toBe('# Guide\n\n## Reading\n\nturn pages\n\n## Later\n\nmore\n')
  })

  it('drops the admin part when it is the last one', () => {
    expect(guideFor(false, `# Guide\n\n## Reading\n\nx\n\n${ADMIN_HEADING}\n\ny\n`)).toBe(
      '# Guide\n\n## Reading\n\nx\n'
    )
  })

  it('finds the admin part in the real guide, so a renamed heading cannot leak it', () => {
    expect(USER_GUIDE).toContain(`\n${ADMIN_HEADING}\n`)
    expect(guideFor(false)).not.toContain('Admin → Users')
    expect(guideFor(false)).toContain('## Send to Kindle')
  })
})
