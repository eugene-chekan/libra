import { useState, type FormEvent, type ReactNode } from 'react'

import { AdminSection, Outcome } from '../admin/AdminSection'
import adminStyles from '../admin/AdminSection.module.css'
import { useActionOutcome } from '../admin/useActionOutcome'
import {
  useInstanceSettings,
  useSendTestEmail,
  useUpdateSettings,
} from '../admin/useInstanceSettings'
import { messageFor } from '../api/errors'
import type { InstanceSettings, SettingsPatch, SmtpSources } from '../api/types'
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

  return <MailSettings shown={settings.data} />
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

type SmtpKey = keyof SmtpSources

/** The text fields: which form value, which setting, and what to say when nothing sets it. */
const TEXT_FIELDS = [
  { form: 'host', key: 'smtp_host', label: 'Mail server', unset: 'Not set.' },
  { form: 'port', key: 'smtp_port', label: 'Port', unset: 'Not set: the default.' },
  { form: 'username', key: 'smtp_username', label: 'Username', unset: 'Not set: no login.' },
  { form: 'from', key: 'smtp_from', label: 'Sender address', unset: 'Not set.' },
] as const satisfies readonly { form: keyof MailForm; key: SmtpKey; label: string; unset: string }[]

/** `smtp_host` → `LIBRA_SMTP_HOST`. */
function envName(key: SmtpKey): string {
  return `LIBRA_${key.toUpperCase()}`
}

/** Where one field's value comes from, in words. */
function sourceHint(key: SmtpKey, shown: InstanceSettings, unset: string): string {
  const source = shown.smtp_sources[key]
  if (source === 'settings') return 'Saved here.'
  if (source === 'environment') return `From ${envName(key)}.`
  return unset
}

function passwordHint(shown: InstanceSettings): string {
  const source = shown.smtp_sources.smtp_password
  if (source === 'settings') return 'Saved here. Leave this empty to keep it.'
  if (source === 'environment') {
    return 'Set in LIBRA_SMTP_PASSWORD. Type one to save it here instead.'
  }
  return 'No password is set.'
}

/** The values in use. The password box always starts empty: the password is never sent back. */
function formFrom(shown: InstanceSettings): MailForm {
  return {
    host: shown.smtp_host ?? '',
    port: String(shown.smtp_port),
    username: shown.smtp_username ?? '',
    password: '',
    from: shown.smtp_from ?? '',
    starttls: shown.smtp_starttls,
  }
}

/**
 * Only the fields the admin changed. A field sent is saved here, and its environment value is no
 * longer used, so a field left as shown must not be sent. An emptied field is sent as null, which
 * gives it back to the environment.
 */
function patchFrom(form: MailForm, shown: InstanceSettings): SettingsPatch {
  const clean = formFrom(shown)
  const patch: SettingsPatch = {}
  if (form.host.trim() !== clean.host) patch.smtp_host = form.host.trim() || null
  if (form.port.trim() !== clean.port) {
    patch.smtp_port = form.port.trim() === '' ? null : Number(form.port.trim())
  }
  if (form.username.trim() !== clean.username) patch.smtp_username = form.username.trim() || null
  if (form.from.trim() !== clean.from) patch.smtp_from = form.from.trim() || null
  if (form.starttls !== clean.starttls) patch.smtp_starttls = form.starttls
  if (form.password !== '') patch.smtp_password = form.password
  return patch
}

/** The one sentence to show, or null when the form is fit to send. The server checks it again. */
function checkMailForm(form: MailForm): string | null {
  const port = form.port.trim()
  if (port !== '' && (!/^\d+$/.test(port) || Number(port) < 1 || Number(port) > 65535)) {
    return 'The port is a whole number from 1 to 65535.'
  }
  if (form.from.trim() !== '' && checkKindleEmail(form.from) !== null) {
    return 'The sender is not an e-mail address.'
  }
  return null
}

type MailAction = 'save' | 'reset' | 'test'

function MailSettings({ shown }: { shown: InstanceSettings }) {
  const update = useUpdateSettings()
  const sendTest = useSendTestEmail()
  const { outcome, settled, say } = useActionOutcome<MailAction>()
  const [form, setForm] = useState<MailForm>(() => formFrom(shown))
  const [testTo, setTestTo] = useState(shown.smtp_from ?? '')

  const changed = Object.keys(patchFrom(form, shown)).length > 0
  const set = (field: keyof MailForm) => (value: string | boolean) =>
    setForm((current) => ({ ...current, [field]: value }))

  /**
   * Sends `patch`, then fills `fields` of the form (all of them by default) with the values the
   * server now uses. An empty test address takes the sender, so a new account can be tested.
   */
  function store(
    action: MailAction,
    patch: SettingsPatch,
    said: (next: InstanceSettings) => string,
    fields?: (keyof MailForm)[]
  ) {
    const done = settled(action, said)
    update.mutate(patch, {
      onSuccess: (next) => {
        const fresh = formFrom(next)
        setForm((current) =>
          fields ? { ...current, ...Object.fromEntries(fields.map((f) => [f, fresh[f]])) } : fresh
        )
        setTestTo((current) => current || (next.smtp_from ?? ''))
        done.onSuccess(next)
      },
      onError: done.onError,
    })
  }

  /** Removes one saved field, so its environment value (or its default) is used again. */
  function reset(key: SmtpKey, label: string, field: keyof MailForm) {
    store(
      'reset',
      { [key]: null },
      (next) =>
        next.smtp_sources[key] === 'environment'
          ? `${label} now comes from ${envName(key)}.`
          : `${label} is no longer saved here.`,
      [field]
    )
  }

  function resetButton(key: SmtpKey, label: string, field: keyof MailForm): ReactNode {
    if (shown.smtp_sources[key] !== 'settings') return null
    return (
      <button
        type="button"
        className={styles.reset}
        disabled={update.isPending}
        aria-label={`Use the environment for ${label}`}
        onClick={() => reset(key, label, field)}
      >
        Use environment
      </button>
    )
  }

  function save(event: FormEvent) {
    event.preventDefault()
    const problem = checkMailForm(form)
    if (problem) {
      say('save', false, problem)
      return
    }
    store('save', patchFrom(form, shown), () => 'Saved.')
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
    ? 'Save your changes first. The test uses the saved values.'
    : !shown.smtp_configured
      ? 'Set a mail server and a sender address first.'
      : null

  return (
    <AdminSection
      title="Send to Kindle email"
      hint="One mail account sends every book. Every reader must add its sender address to the approved list in their Amazon account, or Amazon drops the email."
    >
      <p className={adminStyles.line}>
        {shown.smtp_configured
          ? 'Send to Kindle is on. Each field takes the value saved here, or else its LIBRA_SMTP_ environment variable.'
          : 'Send to Kindle is off. It needs a mail server and a sender address, saved here or in the LIBRA_SMTP_ environment variables.'}
      </p>

      <form className={styles.form} onSubmit={save}>
        {TEXT_FIELDS.map(({ form: field, key, label, unset }) => (
          <Field
            key={key}
            id={key}
            label={label}
            value={form[field]}
            onChange={set(field)}
            hint={
              key === 'smtp_from'
                ? `${sourceHint(key, shown, unset)} Readers approve this address on Amazon.`
                : sourceHint(key, shown, unset)
            }
            action={resetButton(key, label, field)}
          />
        ))}
        <Field
          id="smtp_password"
          label="Password"
          type="password"
          value={form.password}
          onChange={set('password')}
          hint={passwordHint(shown)}
          action={resetButton('smtp_password', 'Password', 'password')}
        />
        <div className={styles.field}>
          <label className={styles.checkboxRow}>
            <input
              type="checkbox"
              checked={form.starttls}
              onChange={(event) => set('starttls')(event.target.checked)}
              aria-describedby="smtp_starttls-hint"
            />
            Use STARTTLS (port 587 needs it)
          </label>
          <div className={styles.hintRow}>
            <p id="smtp_starttls-hint" className={styles.fieldHint}>
              {sourceHint('smtp_starttls', shown, 'Not set: the default.')}
            </p>
            {resetButton('smtp_starttls', 'STARTTLS', 'starttls')}
          </div>
        </div>

        <div className={adminStyles.actionRow}>
          <button
            type="submit"
            className={adminStyles.action}
            disabled={!changed || update.isPending}
          >
            Save
          </button>
        </div>
        <Outcome action="save" outcome={outcome} />
        <Outcome action="reset" outcome={outcome} />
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
  action,
}: {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  type?: 'text' | 'password'
  hint?: string
  /** A small button beside the hint, such as taking the field back to the environment. */
  action?: ReactNode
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
        <div className={styles.hintRow}>
          <p id={`${id}-hint`} className={styles.fieldHint}>
            {hint}
          </p>
          {action}
        </div>
      )}
    </div>
  )
}
