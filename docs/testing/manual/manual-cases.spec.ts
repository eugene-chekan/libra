import { readFileSync } from 'node:fs'

import { expect, test, type Page } from '@playwright/test'

/**
 * The manual test cases of docs/testing/README.md, run step by step in a real browser.
 * Each test is one case: its id is in the title, and each expected result is a screenshot.
 */

const ADMIN = process.env.LIBRA_MT_ADMIN ?? 'admin'
const PASSWORD = process.env.LIBRA_MT_PASSWORD ?? ''
const BOOKS = process.env.LIBRA_MT_BOOKS ?? ''
const SHOTS = process.env.LIBRA_MT_SHOTS ?? 'shots'
const READER = 'reader-mt'
const READER_PASSWORD = 'reader-mt-password'

async function shot(page: Page, name: string) {
  await page.screenshot({ path: `${SHOTS}/${name}.png` })
}

async function signIn(page: Page, user = ADMIN, password = PASSWORD) {
  await page.goto('/login')
  await page.getByLabel('Username').fill(user)
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Sign In' }).click()
  await expect(page).toHaveURL(/\/library$/)
}

async function upload(page: Page, file: string) {
  await page.goto('/library')
  await page.getByRole('button', { name: 'Add Book' }).click()
  await page.getByLabel(/drag an epub here/i).setInputFiles(`${BOOKS}/${file}`)
}

test('TC-01 sign in with the right password', async ({ page }) => {
  await signIn(page)
  await expect(page.getByRole('heading', { name: 'Library' })).toBeVisible()
  await shot(page, 'TC-01')
})

test('TC-02 sign in with a wrong password', async ({ page }) => {
  await page.goto('/login')
  await page.getByLabel('Username').fill(ADMIN)
  await page.getByLabel('Password').fill('not-the-password')
  await page.getByRole('button', { name: 'Sign In' }).click()
  await expect(page.getByRole('alert')).toHaveText('Incorrect username or password.')
  await expect(page).toHaveURL(/\/login/)
  await shot(page, 'TC-02')
})

test('TC-03 a signed-out reader opens a page that needs an account', async ({ page }) => {
  await page.goto('/shelves')
  await expect(page).toHaveURL(/\/login\?next=/)
  await shot(page, 'TC-03a')
  await page.getByLabel('Username').fill(ADMIN)
  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('button', { name: 'Sign In' }).click()
  await expect(page).toHaveURL(/\/shelves$/)
  await shot(page, 'TC-03b')
})

test('TC-04 upload a valid EPUB', async ({ page }) => {
  await signIn(page)
  await upload(page, 'robert-louis-stevenson_prince-otto.epub')
  await expect(page.getByLabel('Title')).toHaveValue(/Prince Otto/, { timeout: 30_000 })
  await expect(page.getByLabel('Author')).toHaveValue(/Stevenson/)
  await shot(page, 'TC-04a')
  await page.getByRole('button', { name: 'Done' }).click()
  await page.goto('/library')
  await expect(page.getByText('1 book')).toBeVisible()
  await shot(page, 'TC-04b')
})

test('TC-05 upload a file that is not an EPUB', async ({ page }) => {
  await signIn(page)
  await page.getByRole('button', { name: 'Add Book' }).click()
  await page.getByLabel(/drag an epub here/i).setInputFiles({
    name: 'notes.txt',
    mimeType: 'text/plain',
    buffer: Buffer.from('not a book'),
  })
  await expect(page.getByText('Only .epub files are supported in this phase')).toBeVisible()
  await shot(page, 'TC-05')
})

test('TC-06 upload a broken EPUB', async ({ page }) => {
  await signIn(page)
  await page.getByRole('button', { name: 'Add Book' }).click()
  await page.getByLabel(/drag an epub here/i).setInputFiles({
    name: 'broken.epub',
    mimeType: 'application/epub+zip',
    buffer: Buffer.from('PK this is not a zip archive'),
  })
  await expect(page.getByText(/Invalid EPUB/)).toBeVisible()
  await shot(page, 'TC-06')
})

test('TC-07 upload the same EPUB a second time', async ({ page }) => {
  await signIn(page)
  const count = page.getByText(/^\d+ books?$/)
  const booksBefore = await count.textContent()
  await upload(page, 'robert-louis-stevenson_prince-otto.epub')
  await page.waitForTimeout(3000)
  await expect(page.getByText('"Prince Otto" is already in the library')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Open the book' })).toBeVisible()
  await shot(page, 'TC-07')
  await page.getByRole('button', { name: 'Cancel' }).click()
  await expect(count).toHaveText(booksBefore ?? '')
})

test('TC-08 open a book and read it', async ({ page }) => {
  await signIn(page)
  await page
    .getByRole('link', { name: /Prince Otto/ })
    .first()
    .click()
  await expect(page.getByRole('heading', { name: /Prince Otto/, level: 1 })).toBeVisible()
  await shot(page, 'TC-08a')
  await page.getByRole('link', { name: 'Start Reading' }).click()
  await expect(page.getByRole('progressbar')).toBeAttached({ timeout: 30_000 })
  await page.waitForTimeout(1500)
  await shot(page, 'TC-08b')
  await page.getByRole('button', { name: 'Next page' }).click()
  await page.waitForTimeout(800)
  await shot(page, 'TC-08c')
})

test('TC-09 edit a book: the year field, boundary values', async ({ page }) => {
  await signIn(page)
  await page
    .getByRole('link', { name: /Prince Otto/ })
    .first()
    .click()
  const results: string[] = []
  for (const year of ['19x5', '-3001', '-500', '99999', '1885']) {
    await page.getByRole('button', { name: 'Edit Book' }).click()
    await page.getByLabel('Year').fill(year)
    await page.getByRole('button', { name: 'Save' }).click()
    const refused = page.getByText(/The year has to be/)
    const closed = page.getByRole('button', { name: 'Edit Book' })
    await expect(refused.or(closed)).toBeVisible()
    if (await refused.isVisible()) {
      await refused.scrollIntoViewIfNeeded()
      await shot(page, `TC-09-${year}`)
      results.push(`${year}: refused`)
      await page.getByRole('button', { name: 'Cancel' }).click()
    } else {
      await shot(page, `TC-09-${year}`)
      results.push(`${year}: saved`)
    }
  }
  test.info().annotations.push({ type: 'observed', description: results.join('; ') })
  expect(results).toEqual([
    '19x5: refused',
    '-3001: refused',
    '-500: saved',
    '99999: refused',
    '1885: saved',
  ])
  await expect(page.getByText(/1885/).first()).toBeVisible()
})

test('TC-10 find a book with the library search', async ({ page }) => {
  await signIn(page)
  const search = page.getByPlaceholder(/Search books/)
  await search.fill('otto')
  await expect(page.getByRole('link', { name: /Prince Otto/ }).first()).toBeVisible()
  await shot(page, 'TC-10a')
  await search.fill('zzzz-no-such-book')
  await page.waitForTimeout(1000)
  await shot(page, 'TC-10b')
})

test('TC-11 make a shelf and put a book on it', async ({ page }) => {
  await signIn(page)
  await page.goto('/shelves')
  await page
    .getByRole('main')
    .getByRole('button', { name: /Manage Shelves|New Shelf/ })
    .click()
  await page.getByLabel('New shelf').fill('Favourites')
  await page.getByRole('button', { name: 'Add', exact: true }).click()
  await expect(page.getByRole('dialog').getByText('Favourites')).toBeVisible()
  await shot(page, 'TC-11a')
  await page.getByRole('button', { name: 'Close' }).click()
  await page.goto('/library')
  await page
    .getByRole('link', { name: /Prince Otto/ })
    .first()
    .click()
  await shot(page, 'TC-11b')
})

test('TC-12 delete the tag the library is filtered by (regression of #80)', async ({ page }) => {
  await signIn(page)
  await page.getByLabel('Main').getByRole('button', { name: 'Manage Tags' }).click()
  await page.getByLabel('New tag').fill('mt-tag')
  await page.getByRole('dialog').getByRole('button', { name: 'Add' }).click()
  await page.getByRole('button', { name: 'Close' }).click()
  await page.getByLabel('Main').getByRole('link', { name: 'mt-tag' }).click()
  await expect(page.getByText('Filtered by:')).toBeVisible()
  await shot(page, 'TC-12a')
  await page.getByLabel('Main').getByRole('button', { name: 'Manage Tags' }).click()
  await page.getByRole('button', { name: 'Delete mt-tag' }).click()
  await page.getByRole('button', { name: 'Delete', exact: true }).click()
  await page.getByRole('button', { name: 'Close' }).click()
  await expect(page.getByText('Filtered by:')).toBeHidden()
  await expect(page).not.toHaveURL(/tags=/)
  await shot(page, 'TC-12b')
})

test('TC-13 a tag name with a space is refused', async ({ page }) => {
  await signIn(page)
  await page.getByLabel('Main').getByRole('button', { name: 'Manage Tags' }).click()
  await page.getByLabel('New tag').fill('lent out')
  await page.getByRole('dialog').getByRole('button', { name: 'Add' }).click()
  await expect(page.getByText(/cannot contain spaces/)).toBeVisible()
  await shot(page, 'TC-13')
})

test('TC-14 a wrong Kindle address is refused', async ({ page }) => {
  await signIn(page)
  await page.getByRole('button', { name: new RegExp(ADMIN, 'i') }).click()
  await page.getByRole('menuitem', { name: /Kindle Email/ }).click()
  await page.getByRole('dialog').getByRole('textbox').fill('not-an-address')
  await page.getByRole('dialog').getByRole('button', { name: 'Save' }).click()
  await expect(page.getByText(/That is not an e-mail address/)).toBeVisible()
  await shot(page, 'TC-14')
})

test('TC-15 the librarian is off in a new installation', async ({ page }) => {
  await signIn(page)
  await page.getByRole('button', { name: 'Librarian' }).click()
  await expect(page.getByText(/The librarian is off/)).toBeVisible()
  await shot(page, 'TC-15')
})

test('TC-16 an admin turns the librarian on, and the books are indexed', async ({ page }) => {
  await signIn(page)
  for (const file of [
    'sax-rohmer_brood-of-the-witch-queen.epub',
    'john-buchan_huntingtower.epub',
    'e-m-forster_aspects-of-the-novel.epub',
  ]) {
    const response = await page.request.post('/api/books/upload', {
      multipart: {
        file: {
          name: file,
          mimeType: 'application/epub+zip',
          buffer: readFileSync(`${BOOKS}/${file}`),
        },
      },
    })
    test.info().annotations.push({ type: 'upload', description: `${file}: ${response.status()}` })
  }
  await page.goto('/admin/librarian')
  await expect(page.getByRole('heading', { name: 'Indexing' })).toBeVisible()
  await shot(page, 'TC-16a')
  await page.getByLabel('API key').fill('mt-not-a-real-key')
  await page.getByRole('button', { name: 'Save key' }).click()
  await expect(page.getByText(/A key is set/)).toBeVisible()
  await page.getByRole('checkbox', { name: 'The librarian is on' }).click()
  await expect(page.getByText('Turned on.')).toBeVisible()
  await shot(page, 'TC-16b')
  await expect
    .poll(
      async () => {
        const progress = await (await page.request.get('/api/settings/librarian')).json()
        return progress.state === 'ready' && progress.indexed === progress.books
          ? 'ready'
          : progress.state
      },
      { timeout: 900_000, intervals: [5_000] }
    )
    .toBe('ready')
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Indexing' })).toBeVisible()
  await page.waitForTimeout(1000)
  await shot(page, 'TC-16c')
})

async function ask(page: Page, question: string) {
  const summaries = page.getByText(/Searched \d+ of \d+ books/)
  // The panel loads the earlier conversation after it opens; count only after that.
  await page.waitForLoadState('networkidle')
  const before = await summaries.count()
  await page.getByLabel('Ask about your library').fill(question)
  await page.getByRole('button', { name: 'Send' }).click()
  await expect(summaries).toHaveCount(before + 1, { timeout: 60_000 })
  await page.waitForTimeout(1500)
  await page.getByText(question).last().scrollIntoViewIfNeeded()
}

test('TC-17 ask the librarian a question the books answer', async ({ page }) => {
  await signIn(page)
  await page.getByRole('button', { name: 'Librarian' }).click()
  await ask(page, 'What does Forster mean by flat and round characters?')
  await shot(page, 'TC-17a')
  await page
    .getByRole('link', { name: /^Cited book/ })
    .first()
    .click()
  await expect(page.locator('h1', { hasText: 'Aspects of the Novel' })).toBeVisible()
  await shot(page, 'TC-17b')
})

test('TC-18 the Send button stays off for an empty question', async ({ page }) => {
  await signIn(page)
  await page.getByRole('button', { name: 'Librarian' }).click()
  await page.getByLabel('Ask about your library').fill('   ')
  await expect(page.getByRole('button', { name: 'Send' })).toBeDisabled()
  await shot(page, 'TC-18')
})

test('TC-19 ask the librarian nonsense', async ({ page }) => {
  await signIn(page)
  await page.getByRole('button', { name: 'Librarian' }).click()
  await page.waitForLoadState('networkidle')
  const citations = page.getByRole('link', { name: /^Cited book/ })
  const before = await citations.count()
  await ask(page, 'qwzx flarb snorkel 7731')
  const reply = page.getByText("I couldn't find anything in your library about that.").last()
  await reply.scrollIntoViewIfNeeded()
  await expect(reply).toBeVisible()
  await expect(citations).toHaveCount(before)
  await shot(page, 'TC-19')
})

test('TC-20 a reader who is not an admin cannot open the admin pages', async ({ page }) => {
  await signIn(page)
  await page.goto('/admin/users')
  await page.getByRole('button', { name: '+ Add User' }).click()
  await page.getByLabel('Username').fill(READER)
  await page.getByLabel('Password').fill(READER_PASSWORD)
  await page.getByRole('button', { name: 'Create' }).click()
  await expect(page.getByText(READER)).toBeVisible()
  await page.context().clearCookies()
  await signIn(page, READER, READER_PASSWORD)
  await expect(page.getByLabel('Main').getByRole('link', { name: 'Admin' })).toHaveCount(0)
  await page.goto('/admin/users')
  await page.waitForTimeout(1000)
  await shot(page, 'TC-20')
  const status = (await page.request.get('/api/users')).status()
  test
    .info()
    .annotations.push({ type: 'observed', description: `GET /api/users as a reader: ${status}` })
  expect(status).toBe(403)
})

test('TC-21 sign out, then the Back button', async ({ page }) => {
  await signIn(page)
  await page.goto('/shelves')
  await expect(page.getByRole('heading', { name: 'Shelves' })).toBeVisible()
  await page.getByRole('button', { name: new RegExp(ADMIN, 'i') }).click()
  await page.getByRole('menuitem', { name: 'Sign Out' }).click()
  await expect(page).toHaveURL(/\/login/)
  await page.goBack()
  await page.waitForTimeout(1000)
  await shot(page, 'TC-21')
  await expect(page).toHaveURL(/\/login/)
})

test('TC-22 the phone layout', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await signIn(page)
  await shot(page, 'TC-22a')
  await page.getByRole('button', { name: /menu/i }).first().click()
  await page.waitForTimeout(500)
  await shot(page, 'TC-22b')
})
