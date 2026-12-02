import { expect, test } from '@playwright/test'

/**
 * The admin Librarian tab, against a real backend. ci.yml starts that backend with the
 * librarian on and a dummy key, so the page shows a real state drawn from the server.
 *
 * It never turns the librarian off: librarian.spec.ts runs at the same time and needs it on.
 * The one value it changes, the passage count, it puts back.
 */
test.describe.configure({ mode: 'serial' })

const LOAD_TIMEOUT = 15_000

test.describe('admin librarian, in a real browser', () => {
  test('reaches the tab, and shows the settings the server holds', async ({ page }) => {
    await page.goto('/admin/users')

    await page.getByRole('link', { name: 'Librarian' }).click()

    await expect(page).toHaveURL(/\/admin\/librarian$/)
    await expect(page.getByRole('checkbox', { name: 'The librarian is on' })).toBeChecked({
      timeout: LOAD_TIMEOUT,
    })
    await expect(page.getByText(/A key is set/)).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Indexing' })).toBeVisible()
  })

  test('saves the passage count, and the server keeps it', async ({ page, request }) => {
    await page.goto('/admin/librarian')
    const field = page.getByLabel('Passages')
    await expect(field).toHaveValue('3', { timeout: LOAD_TIMEOUT })

    await field.fill('4')
    await page.getByRole('button', { name: 'Save', exact: true }).click()
    await expect(page.getByText('Saved.')).toBeVisible()

    const stored = (await (await request.get('/api/settings')).json()) as {
      librarian_passages: number
    }
    expect(stored.librarian_passages).toBe(4)

    const restored = await request.patch('/api/settings', { data: { librarian_passages: 3 } })
    expect(restored.ok()).toBe(true)
  })
})
