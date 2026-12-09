import { useState } from 'react'

import type { LibrarianMethod, LibrarianStatus } from '../api/types'

const KEY = 'libra.librarian.method'

function loadPick(): string | null {
  try {
    return localStorage.getItem(KEY)
  } catch {
    return null
  }
}

/**
 * The search method the reader picked, remembered in the browser. A pick the server no longer
 * offers, such as an LLM method after the key was removed, gives way to the admin's default.
 */
export function useLibrarianMethod(
  status: LibrarianStatus | undefined
): [LibrarianMethod | undefined, (method: LibrarianMethod) => void] {
  const [pick, setPick] = useState(loadPick)
  const offered = status?.methods ?? []
  const method =
    offered.find((m) => m === pick) ?? offered.find((m) => m === status?.default_method)

  function choose(next: LibrarianMethod) {
    setPick(next)
    try {
      localStorage.setItem(KEY, next)
    } catch {
      // A reader with storage turned off still gets what they picked, for this session.
    }
  }

  return [method, choose]
}
