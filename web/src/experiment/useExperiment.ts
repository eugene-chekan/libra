import {
  useMutation,
  useQuery,
  type UseMutationResult,
  type UseQueryResult,
} from '@tanstack/react-query'

import { useApi } from '../api/ApiProvider'
import type {
  ExperimentOverview,
  ExperimentQuestion,
  ExperimentSearchRequest,
  ExperimentSearchResult,
} from '../api/types'
import { queryKeys } from '../queryKeys'

/** How often the overview is read again while the library's books are still being prepared. */
export const PREPARING_REFRESH_MS = 5_000

function preparing(overview: ExperimentOverview | undefined): boolean {
  if (!overview?.available) return false
  const { books_found, books_indexed, books_described } = overview.search
  return books_found > 0 && (books_indexed < books_found || books_described < books_indexed)
}

/** `GET /api/experiment`, read again while books wait to be indexed or described. */
export function useExperiment(): UseQueryResult<ExperimentOverview> {
  const api = useApi()
  return useQuery({
    queryKey: queryKeys.experiment,
    queryFn: () => api.getExperiment(),
    refetchInterval: (query) => (preparing(query.state.data) ? PREPARING_REFRESH_MS : false),
  })
}

/** `GET /api/experiment/questions`. */
export function useExperimentQuestions(): UseQueryResult<ExperimentQuestion[]> {
  const api = useApi()
  return useQuery({
    queryKey: queryKeys.experimentQuestions,
    queryFn: () => api.getExperimentQuestions(),
  })
}

/** `POST /api/experiment/search`. A search changes nothing, so no query is refreshed. */
export function useExperimentSearch(): UseMutationResult<
  ExperimentSearchResult,
  Error,
  ExperimentSearchRequest
> {
  const api = useApi()
  return useMutation({ mutationFn: (request) => api.searchExperiment(request) })
}
