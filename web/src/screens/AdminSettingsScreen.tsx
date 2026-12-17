import { useState, type FormEvent } from 'react'

import { AdminSection, Outcome } from '../admin/AdminSection'
import adminStyles from '../admin/AdminSection.module.css'
import { useActionOutcome } from '../admin/useActionOutcome'
import {
  useInstanceSettings,
  useSendTestEmail,
  useUpdateSettings,
} from '../admin/useInstanceSettings'
import { messageFor } from '../api/errors'
import type { InstanceSettings, SettingsPatch } from '../api/types'
import { checkKindleEmail } from '../widgets/KindleEmailModal'
import { ErrorBlock } from '../widgets/ErrorBlock'
import { SkeletonDelay, SkeletonRows } from '../widgets/Skeleton'
import styles from './AdminSettingsScreen.module.css'

/** `/admin/settings` — the server settings an admin can change while it runs. */
export function AdminSettingsScreen() {
  const settings = useInstanceSettings()

  if (settings.isPending) {
    return (
      <SkeletonDelay>
        <SkeletonRows rows={4} height="52px" />
      </SkeletonDelay>
    )
  }

  if (settings.isError) {
    return (
      <ErrorBlock message={messageFor(settings.error)} onRetry={() => void settings.refetch()} />
    )
  }

  return <MailSettings saved={settings.data} />
}

/** The mail form as typed. The port is text, because a number box can hold half-typed input. */
interface MailForm {
  host: string
  port: string
  username: string
  password: string
  from: string
  starttls: boolean
}

/** The form for the saved settings. The password box always starts empty: it is never sent back. */
function formFrom(saved: InstanceSettings): MailForm {
  return {
    host: saved.smtp_host ?? '',
    port: String(saved.smtp_port),
    username: saved.smtp_username ?? '',
    password: '',
    from: saved.smtp_from ?? '',
    starttls: saved.smtp_starttls,
  }
}

function isChanged(form: MailForm, saved: InstanceSettings): boolean {
  const clean = formFrom(saved)
  return (
    form.host.trim() !== clean.host ||
    form.port.trim() !== clean.port ||
    form.username.trim() !== clean.username ||
    form.from.trim() !== clean.from ||
    form.starttls !== clean.starttls ||
    form.password !== ''
  )
}

/** The one sentence to show, or null when the form is fit to send. The server checks it again. */
function checkMailForm(form: MailForm): string | null {
  const port = Number(form.port.trim())
  if (!/^\d+$/.test(form.port.trim()) || port < 1 || port > 65535) {
    return 'The port is a whole number from 1 to 65535.'
  }
  if (form.from.trim() !== '' && checkKindleEmail(form.from) !== null) {
    return 'The sender is not an e-mail address.'
  }
  if (form.host.trim() !== '' && form.from.trim() === '') {
    return 'A mail server needs a sender address.'
  }
  return null
}

/** What Save sends. An empty password box keeps the saved password, so it is left out. */
function patchFrom(form: MailForm): SettingsPatch {
  return {
    smtp_host: form.host.trim() || null,
    smtp_port: Number(form.port.trim()),
    smtp_username: form.username.trim() || null,
    smtp_from: form.from.trim() || null,
    smtp_starttls: form.starttls,
    ...(form.password !== '' && { smtp_password: form.password }),
  }
}

const IN_USE: Record<NonNullable<InstanceSettings['smtp_in_use']> | 'none', string> = {
  settings: 'Send to Kindle uses the mail account saved here.',
  environment:
    'Send to Kindle uses the mail account from the LIBRA_SMTP_ environment variables. Save a mail server here to use that one instead.',
  none: 'Send to Kindle is off: no mail account is set. Save one here to turn it on.',
}

type MailAction = 'save' | 'environment' | 'password' | 'test'

function MailSettings({ saved }: { saved: InstanceSettings }) {
  const update = useUpdateSettings()
  const sendTest = useSendTestEmail()
  const { outcome, settled, say } = useActionOutcome<MailAction>()
  const [form, setForm] = useState<MailForm>(() => formFrom(saved))
  const [testTo, setTestTo] = useState(saved.smtp_from ?? '')

  const changed = isChanged(form, saved)
  const set = (field: keyof MailForm) => (value: string | boolean) =>
    setForm((current) => ({ ...current, [field]: value }))

  /**
   * Sends `patch`, then puts the saved values back in the form, as the server now has them. An
   * empty test address takes the sender, so a first saved account can be tested at once.
   */
  function store(
    action: MailAction,
    patch: SettingsPatch,
    said: (next: InstanceSettings) => string
  ) {
    const done = settled(action, said)
    update.mutate(patch, {
      onSuccess: (next) => {
        setForm(formFrom(next))
        setTestTo((current) => current || (next.smtp_from ?? ''))
        done.onSuccess(next)
      },
      onError: done.onError,
    })
  }

  function save(event: FormEvent) {
    event.preventDefault()
    const problem = checkMailForm(form)
    if (problem) {
      say('save', false, problem)
      return
    }
    store('save', patchFrom(form), () => 'Saved.')
  }

  function sendTestEmail(event: FormEvent) {
    event.preventDefault()
    sendTest.mutate(
      testTo.trim(),
      settled(
        'test',
        (sent) => `The mail server accepted the email to ${sent.sent_to}. Look for it there.`
      )
    )
  }

  const testBlocked = changed
    ? 'Save your changes first. The test uses the saved account.'
    : saved.smtp_in_use === null
      ? 'Save a mail account first.'
      : null

  return (
    <AdminSection
      title="Send to Kindle email"
      hint="One mail account sends every book. Every reader must add its sender address to the approved list in their Amazon account, or Amazon drops the email."
    >
      <p className={adminStyles.line}>{IN_USE[saved.smtp_in_use ?? 'none']}</p>

      <form className={styles.form} onSubmit={save}>
        <Field id="smtp-host" label="Mail server" value={form.host} onChange={set('host')} />
        <Field id="smtp-port" label="Port" value={form.port} onChange={set('port')} />
        <Field
          id="smtp-username"
          label="Username"
          value={form.username}
          onChange={set('username')}
        />
        <Field
          id="smtp-password"
          label="Password"
          type="password"
          value={form.password}
          onChange={set('password')}
          hint={
            saved.smtp_password_set
              ? 'A password is saved. Leave this empty to keep it.'
              : 'No password is saved.'
          }
        />
        <Field
          id="smtp-from"
          label="Sender address"
          value={form.from}
          onChange={set('from')}
          hint="Readers approve this address on Amazon."
        />
        <label className={styles.checkboxRow}>
          <input
            type="checkbox"
            checked={form.starttls}
            onChange={(event) => set('starttls')(event.target.checked)}
          />
          Use STARTTLS (port 587 needs it)
        </label>

        <div className={adminStyles.actionRow}>
          <button
            type="submit"
            className={adminStyles.action}
            disabled={!changed || update.isPending}
          >
            Save
          </button>
          {saved.smtp_password_set && (
            <button
              type="button"
              className={adminStyles.action}
              disabled={update.isPending}
              onClick={() =>
                store('password', { smtp_password: null }, () => 'The saved password is removed.')
              }
            >
              Remove password
            </button>
          )}
          {saved.smtp_host !== null && (
            <button
              type="button"
              className={adminStyles.action}
              disabled={update.isPending}
              onClick={() =>
                store('environment', { smtp_host: null }, (next) =>
                  next.smtp_in_use === 'environment'
                    ? 'Send to Kindle now uses the environment variables.'
                    : 'The saved server is cleared. The environment sets no mail account.'
                )
              }
            >
              Use the environment
            </button>
          )}
        </div>
        <Outcome action="save" outcome={outcome} />
        <Outcome action="password" outcome={outcome} />
        <Outcome action="environment" outcome={outcome} />
      </form>

      <form className={styles.testForm} onSubmit={sendTestEmail}>
        <Field id="test-to" label="Send a test email to" value={testTo} onChange={setTestTo} />
        <div className={adminStyles.actionRow}>
          <button
            type="submit"
            className={adminStyles.action}
            disabled={testBlocked !== null || testTo.trim() === '' || sendTest.isPending}
          >
            {sendTest.isPending ? 'Sending…' : 'Send test email'}
          </button>
          {testBlocked && <p className={styles.fieldHint}>{testBlocked}</p>}
        </div>
        <Outcome action="test" outcome={outcome} />
      </form>
    </AdminSection>
  )
}

function Field({
  id,
  label,
  value,
  onChange,
  type = 'text',
  hint,
}: {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  type?: 'text' | 'password'
  hint?: string
}) {
  return (
    <div className={styles.field}>
      <label className={styles.label} htmlFor={id}>
        {label}
      </label>
      <input
        id={id}
        className={styles.input}
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        autoComplete={type === 'password' ? 'new-password' : 'off'}
        aria-describedby={hint ? `${id}-hint` : undefined}
      />
      {hint && (
        <p id={`${id}-hint`} className={styles.fieldHint}>
          {hint}
        </p>
      )}
    </div>
  )
}
