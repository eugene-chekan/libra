import { useInfiniteQuery } from '@tanstack/react-query'

import { useApi } from '../api/ApiProvider'
import { queryKeys } from '../queryKeys'

/** `GET /api/events`, newest first; `fetchNextPage` adds the older ones. */
export function useEvents() {
  const api = useApi()
  return useInfiniteQuery({
    queryKey: queryKeys.events,
    queryFn: ({ pageParam }) => api.listEvents(pageParam),
    initialPageParam: null as number | null,
    getNextPageParam: (page) => page.next_before,
  })
}
