import { useQuery, type UseQueryResult } from '@tanstack/react-query'

import { useApi } from '../api/ApiProvider'
import type { Health } from '../api/types'
import { queryKeys } from '../queryKeys'

/** `GET /health`: which build of libra is serving this page. */
export function useHealth(): UseQueryResult<Health> {
  const api = useApi()
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: () => api.health(),
    // A running server cannot change its version under the page, so asking a
    // second time is asking for an answer already on screen.
    staleTime: Infinity,
  })
}

/**
 * Whether a version is a build that is not a release: a Python development release ending in
 * `.devN`, or a pre-release ending in `aN`, `bN` or `rcN` (PEP 440). The `dev` branch carries
 * one, such as `0.3.0.dev0`.
 */
export function isDevBuild(version: string): boolean {
  return /(\.dev\d*|(a|b|rc)\d+)$/.test(version)
}
