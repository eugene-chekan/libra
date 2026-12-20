import { expect, test } from '@playwright/test'

test.describe('help, in a real browser', () => {
  test('opens the user guide from the sidebar', async ({ page }) => {
    await page.goto('/library')

    await page.getByRole('link', { name: 'Help' }).click()

    await expect(page).toHaveURL(/\/help$/)
    await expect(page.getByRole('heading', { name: 'libra user guide', level: 1 })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Send to Kindle', level: 2 })).toBeVisible()
    // The e2e account is an admin, so the admin part is there too.
    await expect(page.getByRole('heading', { name: 'For admins', level: 2 })).toBeVisible()
  })
})
