import { expect, test, type APIRequestContext, type Page } from '@playwright/test'

import { buildReadableEpub } from './epubFixture'

/**
 * The librarian panel, against a real backend. Every signed-in reader can
 * open it — there is no admin/reader branching to cover here, unlike the
 * admin page. What only a real server can show is the round trip: a
 * question actually reaches the backend and streams a real reply back.
 */

/** Types a question into the composer and sends it. */
// Not the onboarding suggestion button: those only render while the
// conversation has no messages yet, and this reader's conversation is one
// persistent record on the server — once any spec run has ever sent a
// message, every later run starts from that same history. Typing into the
// composer works either way, and the suggestion buttons themselves are
// already covered with a fake service at the component level
// (`LibrarianPanel.test.tsx`).
async function ask(page: Page, question: string) {
  await page.getByLabel('Ask about your library').fill(question)
  await page.getByRole('button', { name: 'Send' }).click()
}

// Serial, unlike most specs in this suite: all three tests here sign in as
// the same reader and share that reader's one, unreset conversation record
// (`_get_or_create_conversation` in the backend never makes a second one) —
// two tests sending a message at once would each see the other's turn mixed
// into their own assertions. See shelves.spec.ts for the same pattern
// against shared shelf order.
test.describe.configure({ mode: 'serial' })

/**
 * Uploads one book, then waits until the librarian can search: its model is
 * loaded and at least one book is indexed. Not until every book is indexed:
 * other specs upload books at the same time, so that moment may never come.
 * The first run in CI downloads the embedding model (ci.yml turns the librarian
 * on and caches the model), so this can take a minute or two.
 */
async function readyLibrarian(request: APIRequestContext) {
  const upload = await request.post('/api/books/upload', {
    multipart: {
      file: {
        name: 'librarian-e2e.epub',
        mimeType: 'application/epub+zip',
        buffer: buildReadableEpub({
          title: 'Librarian E2E',
          author: 'E2E Author',
          chapters: ['The Lighthouse', 'The Storm'],
        }),
      },
    },
  })
  expect(upload.ok()).toBe(true)
  await expect
    .poll(
      async () => {
        const response = await request.get('/api/librarian/status')
        const status = (await response.json()) as { state: string; indexed: number }
        return ['ready', 'indexing'].includes(status.state) && status.indexed > 0
      },
      { timeout: 240_000, intervals: [2_000] }
    )
    .toBe(true)
}

test.describe('librarian panel, in a real browser', () => {
  test.beforeAll(async ({ request }) => {
    test.setTimeout(300_000)
    await readyLibrarian(request)
  })

  test('opens over the library, asks a question, gets a streamed reply with a citation', async ({
    page,
  }) => {
    await page.goto('/library')

    await page.getByRole('button', { name: 'Librarian' }).click()
    await expect(page.getByRole('heading', { name: 'Librarian' })).toBeVisible()
    // The page underneath is still there, just dimmed — not gone. Radix's
    // modal dialog marks the rest of the app aria-hidden while open (correct
    // behaviour for assistive tech), so a role query can't see it — this
    // checks the DOM directly instead.
    await expect(page.locator('h1', { hasText: 'Library' })).toBeVisible()

    await ask(page, 'What happens at the lighthouse?')

    // .last(): the same question text, and the same tool-status summary, can
    // already be sitting earlier in this reader's conversation history from
    // a previous run of this spec — only the newest turn proves this run's
    // round trip.
    await expect(page.getByText('What happens at the lighthouse?').last()).toBeVisible()
    await expect(page.getByText(/Searched \d+ of \d+ books/).last()).toBeVisible({
      timeout: 10_000,
    })
    await expect(page.getByRole('link', { name: /^Cited book/ }).last()).toBeVisible()
  })

  test('a citation click navigates the page underneath and keeps the panel open', async ({
    page,
  }) => {
    await page.goto('/library')
    await page.getByRole('button', { name: 'Librarian' }).click()
    await ask(page, 'What happens at the lighthouse?')
    await expect(page.getByText(/Searched \d+ of \d+ books/).last()).toBeVisible({
      timeout: 10_000,
    })

    const citation = page.getByRole('link', { name: /^Cited book/ }).last()
    const bookTitle = await citation.textContent()
    await citation.click()

    await expect(page).toHaveURL(/\/books\/\d+$/)
    await expect(page.getByRole('heading', { name: 'Librarian' })).toBeVisible()
    // The panel stays open across the navigation, so the book page underneath
    // is aria-hidden the same way the library page was above — a DOM locator,
    // not a role query, is what actually proves the right book rendered.
    if (bookTitle) await expect(page.locator('h1', { hasText: bookTitle.trim() })).toBeVisible()
  })

  test("a passage's chapter opens the reader at that chapter", async ({ page }) => {
    await page.goto('/library')
    await page.getByRole('button', { name: 'Librarian' }).click()
    await ask(page, 'What happens at the lighthouse?')
    await expect(page.getByText(/Searched \d+ of \d+ books/).last()).toBeVisible({
      timeout: 10_000,
    })

    await page
      .getByRole('link', { name: /in the reader$/ })
      .last()
      .click()

    await expect(page).toHaveURL(/\/books\/\d+\/read\?chapter=\d+$/)
    await expect(page.getByRole('region').and(page.locator('[aria-busy="false"]'))).toBeVisible({
      timeout: 15_000,
    })
  })

  test('closes on Escape, back to the page underneath', async ({ page }) => {
    await page.goto('/library')
    await page.getByRole('button', { name: 'Librarian' }).click()
    await expect(page.getByRole('heading', { name: 'Librarian' })).toBeVisible()

    await page.keyboard.press('Escape')

    await expect(page.getByRole('heading', { name: 'Librarian' })).toBeHidden()
    await expect(page.getByRole('heading', { name: 'Library' })).toBeVisible()
  })
})
