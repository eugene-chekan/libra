import * as Dialog from '@radix-ui/react-dialog'
import { useId, useState, type FormEvent, type KeyboardEvent } from 'react'

import type { LibrarianMethod } from '../api/types'
import { useBooks } from '../library/useBooks'
import { Icon } from '../widgets/Icon'
import { panelStateText } from './librarianState'
import { useLibrarian } from './LibrarianProvider'
import styles from './LibrarianPanel.module.css'
import { MessageBubble, StreamingBubble } from './MessageBubble'
import { useLibrarianMethod } from './useLibrarianMethod'
import { useLibrarianStatus } from './useLibrarianSettings'

/** The librarian, as a panel over whatever page is open — not its own route. */
export function LibrarianPanel() {
  const {
    isOpen,
    open,
    close,
    messages,
    loadError,
    streaming,
    isSending,
    sendError,
    lastFailedMessage,
    send: sendWith,
    newChat,
  } = useLibrarian()
  const status = useLibrarianStatus()
  const [method, setMethod] = useLibrarianMethod(status.data)
  const [draft, setDraft] = useState('')
  const books = useBooks({ sort: 'title' })
  const firstBook = books.data?.items[0]

  function submit(event?: FormEvent) {
    event?.preventDefault()
    const text = draft.trim()
    if (!text || isSending) return
    send(text)
    setDraft('')
  }

  function send(text: string) {
    sendWith(text, method)
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submit()
    }
  }

  return (
    <Dialog.Root open={isOpen} onOpenChange={(nextOpen) => !nextOpen && close()}>
      {isOpen && (
        <Dialog.Portal>
          <Dialog.Overlay className={styles.overlay} />
          <Dialog.Content className={styles.content}>
            <div className={styles.header}>
              <Dialog.Title className={styles.title}>Librarian</Dialog.Title>
              {/* The only way out that is visible. Clicking outside and Escape both still work,
                  but a phone has no Escape key and this panel covers the whole screen there, so
                  without this the librarian is a room with no door. */}
              <Dialog.Close className={styles.close} aria-label="Close">
                <Icon name="x" size={18} />
              </Dialog.Close>
            </div>
            <div className={styles.toolbar}>
              <MethodPicker
                methods={status.data?.methods ?? []}
                method={method}
                onChange={setMethod}
              />
              <button
                type="button"
                className={styles.newChat}
                onClick={newChat}
                disabled={isSending || messages.length === 0}
              >
                <Icon name="message-square" size={14} />
                New chat
              </button>
            </div>
            <StateLine />

            <div className={styles.messages}>
              {loadError ? (
                <ErrorCard
                  message="Couldn't load your conversation with the librarian."
                  onRetry={open}
                />
              ) : (
                messages.length === 0 &&
                !streaming && (
                  <EmptyState firstBookTitle={firstBook?.title} onPick={(text) => send(text)} />
                )
              )}
              {messages.map((message) => (
                <MessageBubble key={message.id} message={message} />
              ))}
              {streaming && (
                <StreamingBubble
                  toolStatusLabel={
                    streaming.toolStatus?.type === 'tool_status' &&
                    streaming.toolStatus.status === 'searching'
                      ? streaming.toolStatus.label
                      : null
                  }
                  text={streaming.text}
                />
              )}
              {sendError && (
                <ErrorCard
                  message="The librarian is unavailable right now."
                  onRetry={() => lastFailedMessage && send(lastFailedMessage)}
                />
              )}
            </div>

            <div className={styles.composerWrap}>
              <form className={styles.composer} onSubmit={submit}>
                <textarea
                  className={styles.textarea}
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  onKeyDown={onKeyDown}
                  placeholder="Ask about your library…"
                  aria-label="Ask about your library"
                />
                <button
                  type="submit"
                  className={styles.send}
                  disabled={!draft.trim() || isSending}
                  aria-label="Send"
                >
                  <Icon name="send" size={16} />
                </button>
              </form>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      )}
    </Dialog.Root>
  )
}

/** The error-card shape both `loadError` and `sendError` render into — same look, different message. */
function ErrorCard({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className={styles.errorCard} role="alert">
      <div className={styles.errorText}>{message}</div>
      <button type="button" className={styles.retry} onClick={onRetry}>
        <Icon name="rotate-cw" size={12} />
        Try again
      </button>
    </div>
  )
}

function EmptyState({
  firstBookTitle,
  onPick,
}: {
  firstBookTitle: string | undefined
  onPick: (text: string) => void
}) {
  const suggestions = [
    'What should I read next?',
    ...(firstBookTitle
      ? [
          `What are the main themes in ${firstBookTitle}?`,
          `Find me something like ${firstBookTitle}.`,
        ]
      : []),
  ]

  return (
    <div className={styles.empty}>
      <div className={styles.emptyTitle}>Ask about your library</div>
      {suggestions.map((text) => (
        <button key={text} type="button" className={styles.suggestion} onClick={() => onPick(text)}>
          {text}
        </button>
      ))}
    </div>
  )
}

/** The search method for the next questions; hidden until the server says which it offers. */
function MethodPicker({
  methods,
  method,
  onChange,
}: {
  methods: LibrarianMethod[]
  method: LibrarianMethod | undefined
  onChange: (method: LibrarianMethod) => void
}) {
  const id = useId()
  if (methods.length === 0 || method === undefined) return null
  return (
    <div className={styles.methodLabel}>
      <label htmlFor={id}>Search</label>
      <select
        id={id}
        className={styles.methodSelect}
        value={method}
        onChange={(event) => onChange(event.target.value as LibrarianMethod)}
      >
        {methods.map((m) => (
          <option key={m} value={m}>
            {m}
          </option>
        ))}
      </select>
    </div>
  )
}

/** Why the librarian cannot answer fully yet, or nothing once every book is indexed. */
function StateLine() {
  const status = useLibrarianStatus()
  const text = status.data ? panelStateText(status.data) : null
  if (!text) return null
  return (
    <div className={styles.stateLine} role="status">
      {text}
    </div>
  )
}
