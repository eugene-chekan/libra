import { expect, test } from '@playwright/test'

/**
 * The admin Settings tab, against a real backend.
 *
 * The component suite covers the screen against `FakeLibraApi`. What only a real server can
 * show is the whole chain: the saved account is the one the server then uses, and a test email
 * really goes to `smtplib`. The mail server is on `.invalid`, a name that never resolves
 * (RFC 2606), so the test email fails fast with the server's own sentence and nothing is sent.
 *
 * **Serial.** The tests share the one mail account the server has. The last test puts it back
 * as it found it: no server saved, so the environment (none in e2e) is in use.
 */
test.describe.configure({ mode: 'serial' })

// The settings request can queue behind other specs' logins; see admin-maintenance.spec.ts.
const LOAD_TIMEOUT = 15_000

test.describe('admin settings, in a real browser', () => {
  test('reaches the tab from the Users tab', async ({ page }) => {
    await page.goto('/admin/users')

    await page.getByRole('link', { name: 'Settings' }).click()

    await expect(page).toHaveURL(/\/admin\/settings$/)
    await expect(page.getByRole('heading', { name: 'Send to Kindle email' })).toBeVisible({
      timeout: LOAD_TIMEOUT,
    })
  })

  test('saves a mail account, and a test email reaches smtplib', async ({ page, request }) => {
    await page.goto('/admin/settings')
    await expect(page.getByText(/Send to Kindle is off/)).toBeVisible({ timeout: LOAD_TIMEOUT })
    await expect(page.getByLabel('Password', { exact: true })).toHaveAccessibleDescription(
      'No password is set.'
    )
    await page
      .getByLabel('Mail server', { exact: true })
      .fill('mail.invalid', { timeout: LOAD_TIMEOUT })
    await page.getByLabel('Sender address', { exact: true }).fill('books@example.com')
    await page.getByLabel('Password', { exact: true }).fill('e2e-secret')
    await page.getByRole('button', { name: 'Save' }).click()

    await expect(page.getByRole('status')).toHaveText('Saved.')
    await expect(page.getByText(/Send to Kindle is on/)).toBeVisible()
    await expect(page.getByLabel('Mail server', { exact: true })).toHaveAccessibleDescription(
      'Saved here.'
    )
    const me = await (await request.get('/api/auth/me')).json()
    expect(me.kindle_sender).toBe('books@example.com')

    await page.getByRole('button', { name: 'Send test email' }).click()

    await expect(page.getByRole('status')).toHaveText('The mail server could not be reached', {
      timeout: LOAD_TIMEOUT,
    })
  })

  test('never sends the saved password back', async ({ request }) => {
    const response = await request.get('/api/settings')

    expect(await response.text()).not.toContain('e2e-secret')
    expect((await response.json()).smtp_password_set).toBe(true)
  })

  test('saves Resend, and it stays chosen after a reload', async ({ page, request }) => {
    // No test email here: it would call Resend's real API.
    await page.goto('/admin/settings')
    await page.getByRole('radio', { name: 'Resend' }).check({ timeout: LOAD_TIMEOUT })
    await page.getByLabel('API key', { exact: true }).fill('re_e2e_secret')
    await page.getByLabel('Sender address', { exact: true }).fill('libra@mylibra.example')
    await page.getByRole('button', { name: 'Save' }).click()
    await expect(page.getByRole('status')).toHaveText('Saved.')

    await page.reload()

    await expect(page.getByRole('radio', { name: 'Resend' })).toBeChecked({
      timeout: LOAD_TIMEOUT,
    })
    await expect(page.getByLabel('API key', { exact: true })).toHaveAccessibleDescription(
      'Saved here. Leave this empty to keep it.'
    )
    await expect(page.getByLabel('Mail server', { exact: true })).toHaveCount(0)
    const response = await request.get('/api/settings')
    expect(await response.text()).not.toContain('re_e2e_secret')
    const me = await (await request.get('/api/auth/me')).json()
    expect(me.kindle_sender).toBe('libra@mylibra.example')
    await request.patch('/api/settings', {
      data: { email_provider: null, resend_api_key: null, resend_from: null },
    })
  })

  test('gives one field back to the environment, which sets none here', async ({
    page,
    request,
  }) => {
    await page.goto('/admin/settings')

    await page
      .getByRole('button', { name: 'Use the environment for Mail server' })
      .click({ timeout: LOAD_TIMEOUT })

    await expect(page.getByRole('status')).toHaveText('Mail server is no longer saved here.')
    // The e2e server's environment sets no LIBRA_SMTP_HOST, so the field is empty, the sender
    // saved here stays, and Send to Kindle is off.
    await expect(page.getByLabel('Mail server', { exact: true })).toHaveValue('')
    await expect(page.getByLabel('Mail server', { exact: true })).toHaveAccessibleDescription(
      'Not set.'
    )
    await expect(page.getByLabel('Sender address', { exact: true })).toHaveValue(
      'books@example.com'
    )
    await expect(page.getByText(/Send to Kindle is off/)).toBeVisible()
    await request.patch('/api/settings', { data: { smtp_password: null, smtp_from: null } })
  })
})
