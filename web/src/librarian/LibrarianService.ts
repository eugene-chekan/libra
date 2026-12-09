import type { Citation, Conversation, LibrarianMethod } from '../api/types'

export type LibrarianEvent =
  | { type: 'tool_status'; status: 'searching'; label: string }
  | { type: 'tool_status'; status: 'done'; summary: string }
  | { type: 'token'; text: string }
  | ({ type: 'citation' } & Citation)
  | { type: 'done'; message_id: number }

/** Fetching and adding to the reader's newest conversation, and starting a new one. */
export interface LibrarianService {
  getConversation(): Promise<Conversation>
  /** An empty conversation; `getConversation` returns it from now on. */
  newConversation(): Promise<Conversation>
  /** `method` left out searches with the admin's setting. */
  sendMessage(
    conversationId: number,
    content: string,
    method?: LibrarianMethod
  ): AsyncIterable<LibrarianEvent>
}
