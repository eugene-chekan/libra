import { createContext, useContext, useRef, useState, type ReactNode } from 'react'

import type { Citation, LibrarianMessage, LibrarianMethod } from '../api/types'
import type { LibrarianEvent } from './LibrarianService'
import { useLibrarianService } from './LibrarianServiceContext'

interface StreamingState {
  toolStatus: LibrarianEvent | null
  text: string
  citations: Citation[]
}

interface Librarian {
  isOpen: boolean
  open: () => void
  close: () => void
  messages: LibrarianMessage[]
  loadError: Error | null
  streaming: StreamingState | null
  isSending: boolean
  sendError: Error | null
  /** The text that failed to send, so "Try again" can resend it without the composer's draft. */
  lastFailedMessage: string | null
  /** `method` left out searches with the admin's setting. */
  send: (text: string, method?: LibrarianMethod) => void
  /** Starts an empty conversation. The old one stays on the server, out of sight. */
  newChat: () => void
}

const LibrarianContext = createContext<Librarian | null>(null)

/** Turns whatever a rejected promise threw into an `Error`. */
function toError(err: unknown): Error {
  return err instanceof Error ? err : new Error('Something went wrong.')
}

/** Opening the panel, and streaming a reply into it. */
export function LibrarianProvider({ children }: { children: ReactNode }) {
  const service = useLibrarianService()
  const [isOpen, setIsOpen] = useState(false)
  const [conversationId, setConversationId] = useState<number | null>(null)
  const [messages, setMessages] = useState<LibrarianMessage[]>([])
  const [loadError, setLoadError] = useState<Error | null>(null)
  const [streaming, setStreaming] = useState<StreamingState | null>(null)
  const [isSending, setIsSending] = useState(false)
  const [sendError, setSendError] = useState<Error | null>(null)
  const [lastFailedMessage, setLastFailedMessage] = useState<string | null>(null)
  // A ref, not just the `isSending` state: two clicks in the same tick both
  // close over the same pre-update `isSending`, so a state check alone lets
  // both through. The ref is mutated synchronously, so the second call sees
  // the first one's lock immediately.
  const isSendingRef = useRef(false)

  async function ensureConversation(): Promise<number> {
    if (conversationId !== null) return conversationId
    const conversation = await service.getConversation()
    setConversationId(conversation.id)
    setMessages(conversation.messages)
    setLoadError(null)
    return conversation.id
  }

  function open() {
    setIsOpen(true)
    void ensureConversation().catch((err) => setLoadError(toError(err)))
  }

  function close() {
    setIsOpen(false)
  }

  function newChat() {
    if (isSendingRef.current) return
    void service
      .newConversation()
      .then((conversation) => {
        setConversationId(conversation.id)
        setMessages(conversation.messages)
        setLoadError(null)
        setSendError(null)
        setLastFailedMessage(null)
      })
      .catch((err) => {
        // Forgetting the id makes "Try again" read the newest conversation from the server.
        setConversationId(null)
        setLoadError(toError(err))
      })
  }

  function send(text: string, method?: LibrarianMethod) {
    if (isSendingRef.current) return
    isSendingRef.current = true
    setIsSending(true)
    setSendError(null)
    setLastFailedMessage(null)
    setStreaming({ toolStatus: null, text: '', citations: [] })

    void (async () => {
      try {
        const id = await ensureConversation()
        for await (const event of service.sendMessage(id, text, method)) {
          if (event.type === 'tool_status') {
            setStreaming((s) => s && { ...s, toolStatus: event })
          } else if (event.type === 'token') {
            setStreaming((s) => s && { ...s, text: s.text + event.text })
          } else if (event.type === 'citation') {
            const { type: _type, ...citation } = event
            setStreaming((s) => s && { ...s, citations: [...s.citations, citation] })
          } else if (event.type === 'done') {
            const conversation = await service.getConversation()
            setMessages(conversation.messages)
          }
        }
      } catch (err) {
        setSendError(toError(err))
        setLastFailedMessage(text)
      } finally {
        isSendingRef.current = false
        setIsSending(false)
        setStreaming(null)
      }
    })()
  }

  return (
    <LibrarianContext
      value={{
        isOpen,
        open,
        close,
        messages,
        loadError,
        streaming,
        isSending,
        sendError,
        lastFailedMessage,
        send,
        newChat,
      }}
    >
      {children}
    </LibrarianContext>
  )
}

/** The librarian panel's open state and its conversation. */
export function useLibrarian(): Librarian {
  const librarian = useContext(LibrarianContext)
  if (!librarian) throw new Error('useLibrarian must be used inside a LibrarianProvider')
  return librarian
}
