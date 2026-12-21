import { expect, test } from '@playwright/test'

test.describe('the profile page, in a real browser', () => {
  test('a reader changes their password, and their other device is signed out', async ({
    browser,
    request,
    baseURL,
  }) => {
    // An account of its own: a new password would sign every other spec out of the shared one.
    const username = `profile-${Date.now()}`
    const created = await request.post('/api/users', { data: { username, password: 'old-one' } })
    expect(created.ok()).toBe(true)

    const signedIn = async () => {
      const context = await browser.newContext({
        baseURL,
        storageState: { cookies: [], origins: [] },
      })
      const page = await context.newPage()
      await page.goto('/login')
      await page.getByLabel('Username').fill(username)
      await page.getByLabel('Password').fill('old-one')
      await page.getByRole('button', { name: 'Sign In' }).click()
      await expect(page).toHaveURL(/\/library$/)
      return page
    }
    const phone = await signedIn()
    const laptop = await signedIn()

    await laptop.getByRole('button', { name: username }).click()
    await laptop.getByRole('menuitem', { name: 'Profile' }).click()
    await expect(laptop).toHaveURL(/\/profile$/)
    await expect(laptop.getByRole('heading', { name: 'Profile', level: 1 })).toBeVisible()

    await laptop.getByLabel('Current password').fill('old-one')
    await laptop.getByLabel('New password', { exact: true }).fill('new-one')
    await laptop.getByLabel('New password again').fill('new-one')
    await laptop.getByRole('button', { name: 'Change password' }).click()
    await expect(laptop.getByRole('status')).toHaveText(/Password changed/)

    await laptop.reload()
    await expect(laptop.getByRole('heading', { name: 'Profile', level: 1 })).toBeVisible()
    await phone.reload()
    await expect(phone).toHaveURL(/\/login/)

    await laptop.context().close()
    await phone.context().close()
  })
})
