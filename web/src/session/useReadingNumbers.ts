import { useQuery, type UseQueryResult } from '@tanstack/react-query'

import { useApi } from '../api/ApiProvider'
import type { ReadingNumbers } from '../api/types'
import { queryKeys } from '../queryKeys'

/** `GET /api/users/me/reading` for the signed-in reader. */
export function useReadingNumbers(userId: number): UseQueryResult<ReadingNumbers> {
  const api = useApi()
  return useQuery({
    queryKey: queryKeys.readingNumbers(userId),
    queryFn: () => api.readingNumbers(),
  })
}
