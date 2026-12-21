import { expect, test } from '@playwright/test'

test('the events log shows what an admin just did, and not a mistyped name', async ({
  page,
  request,
  playwright,
  baseURL,
}) => {
  const username = `logged-${Date.now()}`
  const created = await request.post('/api/users', { data: { username, password: 'pw' } })
  expect(created.ok()).toBe(true)
  const stranger = await playwright.request.newContext({
    baseURL,
    storageState: { cookies: [], origins: [] },
  })
  const typo = `typo-${Date.now()}`
  await stranger.post('/api/auth/login', { data: { username: typo, password: 'x' } })
  await stranger.dispose()

  await page.goto('/admin/users')
  await page.getByRole('link', { name: 'Events' }).click()

  const events = page.getByRole('list', { name: 'Events' })
  await expect(events.getByText(`created the account ${username}`)).toBeVisible()
  await expect(events.getByText('Failed sign-in with an unknown username').first()).toBeVisible()
  await expect(events.getByText(typo)).toHaveCount(0)
})
