import { useState } from 'react'

import { messageFor } from '../api/errors'

/** What the last action on an admin tab did, and which action it was. */
export interface ActionOutcome<A extends string> {
  action: A
  ok: boolean
  said: string
}

/**
 * One outcome for the whole tab, so only the most recently settled action speaks. `settled` makes
 * the `onSuccess` and `onError` handlers for one mutation; `say` sets an outcome directly.
 */
export function useActionOutcome<A extends string>() {
  const [outcome, setOutcome] = useState<ActionOutcome<A> | null>(null)

  function settled<T>(action: A, said: (value: T) => string) {
    return {
      onSuccess: (value: T) => say(action, true, said(value)),
      onError: (err: Error) => say(action, false, messageFor(err)),
    }
  }

  function say(action: A, ok: boolean, said: string) {
    setOutcome({ action, ok, said })
  }

  return { outcome, settled, say }
}
