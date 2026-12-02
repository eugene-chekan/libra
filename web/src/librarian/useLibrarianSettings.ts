import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from '@tanstack/react-query'

import { useApi } from '../api/ApiProvider'
import type {
  InstanceSettings,
  InstanceSettingsPatch,
  LibrarianProgress,
  LibrarianState,
  LibrarianStatus,
} from '../api/types'
import { queryKeys } from '../queryKeys'

/** How often the progress and the status are read again while the librarian is busy. */
export const BUSY_REFRESH_MS = 3_000

/** States that change by themselves, so the screen keeps asking. */
const BUSY: LibrarianState[] = ['downloading', 'indexing']

function whileBusy(state: LibrarianState | undefined): number | false {
  return state && BUSY.includes(state) ? BUSY_REFRESH_MS : false
}

/** `GET /api/settings`. */
export function useInstanceSettings(): UseQueryResult<InstanceSettings> {
  const api = useApi()
  return useQuery({ queryKey: queryKeys.settings, queryFn: () => api.getSettings() })
}

/** A settings change can turn the librarian on or off, so every librarian query is read again. */
function useLibrarianRefresh(): () => void {
  const queryClient = useQueryClient()
  return () => {
    void queryClient.invalidateQueries({ queryKey: queryKeys.settings })
    void queryClient.invalidateQueries({ queryKey: queryKeys.librarianProgress })
    void queryClient.invalidateQueries({ queryKey: queryKeys.librarianStatus })
  }
}

/** `PATCH /api/settings`. */
export function useUpdateSettings(): UseMutationResult<
  InstanceSettings,
  Error,
  InstanceSettingsPatch
> {
  const api = useApi()
  const refresh = useLibrarianRefresh()
  return useMutation({
    mutationFn: (patch: InstanceSettingsPatch) => api.updateSettings(patch),
    onSuccess: refresh,
  })
}

/** `GET /api/settings/librarian`, read again every few seconds while the librarian is busy. */
export function useLibrarianProgress(): UseQueryResult<LibrarianProgress> {
  const api = useApi()
  return useQuery({
    queryKey: queryKeys.librarianProgress,
    queryFn: () => api.getLibrarianProgress(),
    refetchInterval: (query) => whileBusy(query.state.data?.state),
  })
}

/** `POST /api/settings/librarian/retry`. */
export function useRetryLibrarian(): UseMutationResult<LibrarianProgress, Error, void> {
  const api = useApi()
  const refresh = useLibrarianRefresh()
  return useMutation({ mutationFn: () => api.retryLibrarian(), onSuccess: refresh })
}

/** `GET /api/librarian/status`, for the panel; read again while the librarian is busy. */
export function useLibrarianStatus(): UseQueryResult<LibrarianStatus> {
  const api = useApi()
  return useQuery({
    queryKey: queryKeys.librarianStatus,
    queryFn: () => api.getLibrarianStatus(),
    refetchInterval: (query) => whileBusy(query.state.data?.state),
  })
}
