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

const SAVED = {
  smtp_host: 'mail.example.com',
  smtp_username: 'books',
  smtp_password: 'secret',
  smtp_from: 'books@example.com',
}

/** The `LIBRA_SMTP_*` account but its sender, which `kindleSender` gives. */
const ENVIRONMENT = {
  host: 'smtp.env.example',
  port: 2525,
  username: 'env-user',
  password: 'env-secret',
}

describe('AdminSettingsScreen', () => {
  it('says Send to Kindle is off when no account is set anywhere', async () => {
    renderScreen()

    expect(await screen.findByText(/Send to Kindle is off/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Send test email' })).toBeDisabled()
    expect(screen.getByText('Save a mail account first.')).toBeInTheDocument()
  })

  it('shows the environment account in the form while it is in use', async () => {
    renderScreen({ kindleSender: 'env@example.com', environmentSmtp: ENVIRONMENT })

    expect(await screen.findByText(/LIBRA_SMTP_ environment variables/)).toBeInTheDocument()
    expect(screen.getByLabelText('Mail server')).toHaveValue('smtp.env.example')
    expect(screen.getByLabelText('Port')).toHaveValue('2525')
    expect(screen.getByLabelText('Username')).toHaveValue('env-user')
    expect(screen.getByLabelText('Sender address')).toHaveValue('env@example.com')
    expect(screen.getByLabelText('Password')).toHaveValue('')
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription(
      'A password is set in LIBRA_SMTP_PASSWORD. To save this account here, type it again.'
    )
    expect(screen.getByLabelText('Send a test email to')).toHaveValue('env@example.com')
    expect(screen.queryByRole('button', { name: 'Use the environment' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Remove password' })).not.toBeInTheDocument()
  })

  it('leaves the form empty when no account is set anywhere', async () => {
    renderScreen()

    expect(await screen.findByLabelText('Mail server')).toHaveValue('')
    expect(screen.getByLabelText('Sender address')).toHaveValue('')
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription('No password is set.')
  })

  it('asks for the password when the environment account moves to this page', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ kindleSender: 'env@example.com', environmentSmtp: ENVIRONMENT })

    const port = await screen.findByLabelText('Port')
    await user.clear(port)
    await user.type(port, '465')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Type the password. This page cannot copy it from LIBRA_SMTP_PASSWORD.'
    )
    expect(api.calls).not.toContain('updateSettings')

    await user.type(screen.getByLabelText('Password'), 'env-secret')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Saved.')
    expect(api.settings).toMatchObject({
      smtp_host: 'smtp.env.example',
      smtp_port: 465,
      smtp_password: 'env-secret',
    })
    expect(screen.getByText('Send to Kindle uses the mail account saved here.')).toBeInTheDocument()
  })

  it('fills the form from the saved account, but never the password', async () => {
    renderScreen({ settings: SAVED })

    expect(await screen.findByLabelText('Mail server')).toHaveValue('mail.example.com')
    expect(screen.getByLabelText('Sender address')).toHaveValue('books@example.com')
    expect(screen.getByLabelText('Password')).toHaveValue('')
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription(
      'A password is saved here. Leave this empty to keep it.'
    )
    expect(screen.getByText('Send to Kindle uses the mail account saved here.')).toBeInTheDocument()
  })

  it('saves a new account, and the server then uses it', async () => {
    const user = userEvent.setup()
    const api = renderScreen()

    await user.type(await screen.findByLabelText('Mail server'), 'mail.example.com')
    await user.type(screen.getByLabelText('Sender address'), 'books@example.com')
    await user.type(screen.getByLabelText('Password'), 'secret')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent('Saved.')
    expect(screen.getByText('Send to Kindle uses the mail account saved here.')).toBeInTheDocument()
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

  it('stops a server with no sender before it reaches the server', async () => {
    const user = userEvent.setup()
    const api = renderScreen()

    await user.type(await screen.findByLabelText('Mail server'), 'mail.example.com')
    await user.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByRole('status')).toHaveTextContent(
      'A mail server needs a sender address.'
    )
    expect(api.calls).not.toContain('updateSettings')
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
    renderScreen({ settings: SAVED })

    expect(await screen.findByRole('button', { name: 'Save' })).toBeDisabled()
  })

  it('removes the saved password', async () => {
    const user = userEvent.setup()
    const api = renderScreen({ settings: SAVED })

    await user.click(await screen.findByRole('button', { name: 'Remove password' }))

    expect(await screen.findByRole('status')).toHaveTextContent('The saved password is removed.')
    expect(screen.getByLabelText('Password')).toHaveAccessibleDescription('No password is set.')
    expect(api.settings.smtp_password).toBeNull()
  })

  it('goes back to the environment account, and shows it in the form', async () => {
    const user = userEvent.setup()
    renderScreen({ settings: SAVED, kindleSender: 'env@example.com', environmentSmtp: ENVIRONMENT })

    await user.click(await screen.findByRole('button', { name: 'Use the environment' }))

    expect(await screen.findByRole('status')).toHaveTextContent(
      'Send to Kindle now uses the environment variables.'
    )
    expect(screen.getByLabelText('Mail server')).toHaveValue('smtp.env.example')
    expect(screen.getByLabelText('Sender address')).toHaveValue('env@example.com')
    expect(screen.queryByRole('button', { name: 'Use the environment' })).not.toBeInTheDocument()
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
      screen.getByText('Save your changes first. The test uses the account in use.')
    ).toBeInTheDocument()
  })
})
