import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'

import { useApi } from '../api/ApiProvider'
import { messageFor } from '../api/errors'
import type { User } from '../api/types'
import { useSession } from '../session/SessionProvider'
import { useReadingNumbers } from '../session/useReadingNumbers'
import { useSaveKindleEmail } from '../session/useSaveKindleEmail'
import shell from '../shell/AppShell.module.css'
import { Count, Counts } from '../widgets/Counts'
import { ErrorBlock } from '../widgets/ErrorBlock'
import { Field } from '../widgets/Field'
import fieldStyles from '../widgets/Field.module.css'
import { checkKindleEmail, SenderHelp } from '../widgets/KindleEmailModal'
import { Outcome, Section } from '../widgets/Section'
import sectionStyles from '../widgets/Section.module.css'
import { useActionOutcome } from '../widgets/useActionOutcome'
import styles from './ProfileScreen.module.css'

export const PASSWORDS_DIFFER = 'The two new passwords are not the same.'

/** `/profile` — the signed-in reader's own account. */
export function ProfileScreen() {
  const { status } = useSession()
  if (status.status !== 'signed-in') return null
  const { user } = status

  return (
    <>
      <h1 className={`${shell.pageTitle} ${styles.title}`}>Profile</h1>
      <Account user={user} />
      <Reading userId={user.id} />
      <KindleEmail user={user} />
      <Password user={user} />
    </>
  )
}

function Account({ user }: { user: User }) {
  const since = new Date(user.created_at).toLocaleDateString(undefined, { dateStyle: 'long' })
  return (
    <Section title="Account">
      <dl className={styles.facts}>
        <dt>Username</dt>
        <dd>{user.username}</dd>
        <dt>Role</dt>
        <dd>{user.is_admin ? 'Admin' : 'Reader'}</dd>
        <dt>Here since</dt>
        <dd>{since}</dd>
      </dl>
    </Section>
  )
}

function Reading({ userId }: { userId: number }) {
  const numbers = useReadingNumbers(userId)
  return (
    <Section title="Reading" hint="Only you see these numbers.">
      {numbers.isError && (
        <ErrorBlock message={messageFor(numbers.error)} onRetry={() => void numbers.refetch()} />
      )}
      {numbers.data && (
        <Counts>
          <Count label="Finished" value={numbers.data.finished} />
          <Count label="Reading now" value={numbers.data.reading} />
          <Count label="Notes" value={numbers.data.notes} />
        </Counts>
      )}
    </Section>
  )
}

function KindleEmail({ user }: { user: User }) {
  const [email, setEmail] = useState(user.kindle_email ?? '')
  const save = useMutation({ mutationFn: useSaveKindleEmail() })
  const { outcome, settled, say } = useActionOutcome<'kindle'>()

  function submit(event: FormEvent) {
    event.preventDefault()
    const problem = checkKindleEmail(email)
    if (problem) {
      say('kindle', false, problem)
      return
    }
    save.mutate(
      email.trim() || null,
      settled('kindle', () => 'Saved.')
    )
  }

  return (
    <Section title="Kindle email" hint="Where Send to Kindle sends your books.">
      <form className={fieldStyles.form} onSubmit={submit}>
        <Field
          id="kindle-email"
          label="Send-to-Kindle address"
          value={email}
          onChange={setEmail}
          placeholder="you_a1b2c3@kindle.com"
        />
        <SenderHelp />
        <div className={styles.submit}>
          <button type="submit" className={sectionStyles.action} disabled={save.isPending}>
            Save
          </button>
        </div>
        <Outcome action="kindle" outcome={outcome} />
      </form>
    </Section>
  )
}

const EMPTY = { current: '', next: '', again: '' }

function Password({ user }: { user: User }) {
  const api = useApi()
  const [form, setForm] = useState(EMPTY)
  const { outcome, settled, say } = useActionOutcome<'password'>()
  const change = useMutation({
    mutationFn: () =>
      api.updateUser(user.id, { password: form.next, current_password: form.current }),
    onSuccess: () => setForm(EMPTY),
  })
  const set = (field: keyof typeof EMPTY) => (value: string) =>
    setForm((typed) => ({ ...typed, [field]: value }))

  function submit(event: FormEvent) {
    event.preventDefault()
    if (form.next !== form.again) {
      say('password', false, PASSWORDS_DIFFER)
      return
    }
    change.mutate(
      undefined,
      settled('password', () => 'Password changed. Your other devices are signed out.')
    )
  }

  return (
    <Section title="Password" hint="A new password signs out your other devices.">
      <form className={fieldStyles.form} onSubmit={submit}>
        <Field
          id="current-password"
          label="Current password"
          type="password"
          autoComplete="current-password"
          value={form.current}
          onChange={set('current')}
        />
        <Field
          id="new-password"
          label="New password"
          type="password"
          value={form.next}
          onChange={set('next')}
        />
        <Field
          id="new-password-again"
          label="New password again"
          type="password"
          value={form.again}
          onChange={set('again')}
        />
        <button
          type="submit"
          className={sectionStyles.action}
          disabled={!form.current || !form.next || !form.again || change.isPending}
        >
          Change password
        </button>
        <Outcome action="password" outcome={outcome} />
      </form>
    </Section>
  )
}
