import { describe, expect, it } from 'vitest'

import { ADMIN_HEADING, guideFor, sectionsOf, slugOf, USER_GUIDE } from './userGuide'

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

describe('sectionsOf', () => {
  it('lists the second and third level headings, in order', () => {
    const text =
      '# Guide\n\n## Reading\n\nturn ## pages\n\n### On a phone\n\n#### Deeper\n\n## Tags\n'

    expect(sectionsOf(text)).toEqual([
      { id: 'reading', title: 'Reading', level: 2 },
      { id: 'on-a-phone', title: 'On a phone', level: 3 },
      { id: 'tags', title: 'Tags', level: 2 },
    ])
  })

  it('gives every section of the real guide its own address', () => {
    const ids = sectionsOf(USER_GUIDE).map((section) => section.id)

    expect(ids.length).toBeGreaterThan(0)
    expect(new Set(ids).size).toBe(ids.length)
  })
})

describe('slugOf', () => {
  it('makes a plain address out of a heading', () => {
    expect(slugOf("A book's page")).toBe('a-books-page')
    expect(slugOf('Settings: email for Send to Kindle')).toBe('settings-email-for-send-to-kindle')
  })
})
