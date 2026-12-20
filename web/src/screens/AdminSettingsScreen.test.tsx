import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { ApiProvider } from '../api/ApiProvider'
import { fakeUser, FakeLibraApi } from '../api/FakeLibraApi'
import { createQueryClient } from '../queryClient'
import { AdminSettingsScreen } from './AdminSettingsScreen'

type Options = NonNullable<ConstructorParameters<typeof FakeLibraApi>[0]>

function renderScreen(overrides: Omit<Options, 'users' | 'signedInAs'> = {}) {
  const admin = fakeUser({ is_admin: true })
  const api = new FakeLibraApi({ users: [admin], signedInAs: admin, ...overrides })
  render(
    <ApiProvider api={api}>
      <QueryClientProvider client={createQueryClient()}>
        <MemoryRouter>
          <AdminSettingsScreen />
        </MemoryRouter>
      </QueryClientProvider>
    </ApiProvider>
  )
  return api
}

/** A whole account saved on the page. */
const SAVED = {
  smtp_host: 'mail.example.com',
  smtp_username: 'books',
  smtp_password: 'secret',
  smtp_from: 'books@example.com',
}

/** The `LIBRA_SMTP_*` variables; `kindleSender` is `LIBRA_SMTP_FROM`. */
const ENV = {
  kindleSender: 'env@example.com',
  environmentMail: {
    host: 'smtp.env.example',
    port: 2525,
    username: 'env-user',
    password: 'env-secret',
  },
}

describe('AdminSettingsScreen', () => {
  it('says Send to Kindle is off and leaves the form empty when nothing sets an account', async () => {
    renderScreen()

    expect(await screen.findByText(/Send to Kindle is off/)).toBeInTheDocument()
    expect(screen.getByLabelText('Mail server')).toHaveValue('')
    expect(screen.getByLabelText('Sender address')).toHaveValue('')
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription('No password is set.')
    expect(screen.getByRole('button', { name: 'Send test email' })).toBeDisabled()
    expect(screen.getByText('Set a mail server and a sender address first.')).toBeInTheDocument()
  })

  it('shows each environment value, and says where it comes from', async () => {
    renderScreen(ENV)

    expect(await screen.findByLabelText('Mail server')).toHaveValue('smtp.env.example')
    expect(screen.getByLabelText('Mail server')).toHaveAccessibleDescription(
      'From LIBRA_SMTP_HOST.'
    )
    expect(screen.getByLabelText('Port')).toHaveValue('2525')
    expect(screen.getByLabelText('Username')).toHaveValue('env-user')
    expect(screen.getByLabelText('Sender address')).toHaveValue('env@example.com')
    expect(screen.getByLabelText('Password')).toHaveValue('')
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription(
      'Set in LIBRA_SMTP_PASSWORD. Type one to save it here instead.'
    )
    expect(screen.getByText(/Send to Kindle is on/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /Use the environment/ })).not.toBeInTheDocument()
  })

  it('saves only the field that changed, and the others keep coming from the environment', async () => {
    const user = userEvent.setup()
    const api = renderScreen(ENV)

    const port = await screen.findByLabelText('Port')
    await user.clear(port)
    await user.type(port, '465')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Saved.')
    expect(api.settings).toMatchObject({ smtp_port: 465, smtp_host: null, smtp_password: null })
    expect(screen.getByLabelText('Port')).toHaveAccessibleDescription('Saved here.')
    expect(screen.getByLabelText('Mail server')).toHaveAccessibleDescription(
      'From LIBRA_SMTP_HOST.'
    )
  })

  it('gives an emptied field back to the environment', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ ...ENV, settings: SAVED })

    await user.clear(await screen.findByLabelText('Username'))
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Saved.')
    expect(api.settings.smtp_username).toBeNull()
    expect(screen.getByLabelText('Username')).toHaveValue('env-user')
  })

  it('takes one field back to the environment with its own button', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ ...ENV, settings: SAVED })

    await user.click(
      await screen.findByRole('button', { name: 'Use the environment for Mail server' })
    )

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Mail server now comes from LIBRA_SMTP_HOST.'
    )
    expect(screen.getByLabelText('Mail server')).toHaveValue('smtp.env.example')
    expect(api.settings.smtp_host).toBeNull()
    expect(api.settings.smtp_from).toBe('books@example.com')
  })

  it('keeps what is typed in the other fields when one field goes back', async () => {
    const user = userEvent.setup()
    renderScreen({ ...ENV, settings: SAVED })

    await user.type(await screen.findByLabelText('Sender address'), '.uk')
    await user.click(screen.getByRole('button', { name: 'Use the environment for Mail server' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Mail server now comes from')
    expect(screen.getByLabelText('Sender address')).toHaveValue('books@example.com.uk')
  })

  it('removes a saved password that the environment does not set', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ settings: SAVED })

    await user.click(
      await screen.findByRole('button', { name: 'Use the environment for Password' })
    )

    expect(await screen.findByRole('status')).toHaveTextContent('Password is no longer saved here.')
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription('No password is set.')
    expect(api.settings.smtp_password).toBeNull()
  })

  it('saves a new account, and it can be tested at once', async () => {
    const user = userEvent.setup()
    const api = renderScreen()

    await user.type(await screen.findByLabelText('Mail server'), 'mail.example.com')
    await user.type(screen.getByLabelText('Sender address'), 'books@example.com')
    await user.type(screen.getByLabelText('Password'), 'secret')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Saved.')
    expect(screen.getByText(/Send to Kindle is on/)).toBeInTheDocument()
    expect(screen.getByLabelText('Password')).toHaveValue('')
    expect(screen.getByLabelText('Send a test email to')).toHaveValue('books@example.com')
    expect(screen.getByRole('button', { name: 'Send test email' })).toBeEnabled()
    expect(api.settings).toMatchObject({ smtp_host: 'mail.example.com', smtp_password: 'secret' })
  })

  it('keeps the saved password when the password box is left empty', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ settings: SAVED })

    const port = await screen.findByLabelText('Port')
    await user.clear(port)
    await user.type(port, '2525')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Saved.')
    expect(api.settings).toMatchObject({ smtp_port: 2525, smtp_password: 'secret' })
  })

  it('refuses a port that is not a number from 1 to 65535', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ settings: SAVED })

    const port = await screen.findByLabelText('Port')
    await user.clear(port)
    await user.type(port, '70000')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent(
      'The port is a whole number from 1 to 65535.'
    )
    expect(api.calls).not.toContain('updateSettings')
  })

  it('has nothing to save until something changes', async () => {
    renderScreen(ENV)

    expect(await screen.findByRole('button', { name: 'Save' })).toBeDisabled()
  })

  it('sends a test email to the sender address by default', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ settings: SAVED })

    await user.click(await screen.findByRole('button', { name: 'Send test email' }))

    expect(await screen.findByRole('status')).toHaveTextContent(
      'The mail server accepted the email to books@example.com.'
    )
    expect(api.testEmails).toEqual([{ to: 'books@example.com', from: 'books@example.com' }])
  })

  it('shows what the mail server said when the test fails', async () => {
    const user = userEvent.setup()
    renderScreen({ settings: SAVED, kindleFailure: 'The mail server rejected our credentials' })

    await user.click(await screen.findByRole('button', { name: 'Send test email' }))

    expect(await screen.findByRole('status')).toHaveTextContent(
      'The mail server rejected our credentials'
    )
  })

  it('will not test while the form has changes that are not saved', async () => {
    const user = userEvent.setup()
    renderScreen({ settings: SAVED })

    await user.type(await screen.findByLabelText('Username'), 'x')

    expect(screen.getByRole('button', { name: 'Send test email' })).toBeDisabled()
    expect(
      screen.getByText('Save your changes first. The test uses the saved values.')
    ).toBeInTheDocument()
  })

  it('shows only the fields of the provider chosen', async () => {
    const user = userEvent.setup()
    renderScreen()

    await user.click(await screen.findByRole('radio', { name: 'Resend' }))

    expect(screen.getByLabelText('API key')).toHaveValue('')
    expect(screen.getByLabelText('Sender address')).toHaveValue('')
    expect(screen.queryByLabelText('Mail server')).not.toBeInTheDocument()
    expect(screen.getByRole('group', { name: 'Send with' })).toBeInTheDocument()
  })

  it('saves Resend with its own fields only, and never shows the key again', async () => {
    const user = userEvent.setup()
    const api = renderScreen()

    await user.click(await screen.findByRole('radio', { name: 'Resend' }))
    await user.type(screen.getByLabelText('API key'), 're_secret')
    await user.type(screen.getByLabelText('Sender address'), 'libra@mylibra.net')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Saved.')
    expect(api.settings).toMatchObject({
      email_provider: 'resend',
      resend_api_key: 're_secret',
      resend_from: 'libra@mylibra.net',
      smtp_host: null,
      smtp_from: null,
    })
    expect(screen.getByLabelText('API key')).toHaveValue('')
    expect(screen.getByLabelText('API key')).toHaveAccessibleDescription(
      'Saved here. Leave this empty to keep it.'
    )
    expect(screen.getByText(/Send to Kindle is on/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Send test email' })).toBeEnabled()
  })

  it('switches back to SMTP with the SMTP account as it was', async () => {
    const user = userEvent.setup()
    const api = renderScreen({
      settings: { ...SAVED, email_provider: 'resend', resend_from: 'libra@mylibra.net' },
    })

    await user.click(await screen.findByRole('radio', { name: 'SMTP' }))
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Saved.')
    expect(api.settings).toMatchObject({ email_provider: 'smtp', resend_from: 'libra@mylibra.net' })
    expect(screen.getByLabelText('Mail server')).toHaveValue('mail.example.com')
  })

  it('takes the provider back to the environment with its own button', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ settings: { email_provider: 'resend' } })

    await user.click(
      await screen.findByRole('button', { name: 'Use the environment for Send with' })
    )

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Send with is no longer saved here.'
    )
    expect(api.settings.email_provider).toBeNull()
    expect(screen.getByRole('radio', { name: 'SMTP' })).toBeChecked()
  })
})
