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

  test('the contents stay in view and lead to a section', async ({ page }) => {
    await page.goto('/help')
    const contents = page.getByRole('navigation', { name: 'On this page' })
    const link = contents.getByRole('link', { name: 'Send to Kindle', exact: true })

    await expect(contents.getByRole('button')).toBeHidden()
    await link.click()

    await expect(page).toHaveURL(/\/help#send-to-kindle$/)
    await expect(page.getByRole('heading', { name: 'Send to Kindle', level: 2 })).toBeInViewport()
    await expect(link).toBeInViewport()
  })

  test('an address with a section opens the guide there', async ({ page }) => {
    await page.goto('/help#maintenance')

    await expect(page.getByRole('heading', { name: 'Maintenance', level: 3 })).toBeInViewport()
  })

  test('on a phone the contents open and close, and never cover the section', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await page.goto('/help')
    const contents = page.getByRole('navigation', { name: 'On this page' })
    const toggle = contents.getByRole('button', { name: 'On this page' })
    const link = contents.getByRole('link', { name: 'Notes', exact: true })

    await expect(link).toBeHidden()
    await toggle.click()
    await link.click()

    await expect(link).toBeHidden()
    const heading = page.getByRole('heading', { name: 'Notes', level: 2 })
    await expect(heading).toBeInViewport()
    // Still in reach after the jump, and above the heading, not over it.
    await expect(toggle).toBeInViewport()
    const bar = (await toggle.boundingBox())!
    const title = (await heading.boundingBox())!
    expect(bar.y + bar.height).toBeLessThanOrEqual(title.y)
  })
})
