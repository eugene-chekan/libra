import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from '@tanstack/react-query'

import { useApi } from '../api/ApiProvider'
import type { EmailTest, InstanceSettings, SettingsPatch } from '../api/types'
import { queryKeys } from '../queryKeys'

/** `GET /api/settings`. */
export function useInstanceSettings(): UseQueryResult<InstanceSettings> {
  const api = useApi()
  return useQuery({ queryKey: queryKeys.settings, queryFn: () => api.getSettings() })
}

/** `PATCH /api/settings`. The answer is the whole new state, so it replaces the cached one. */
export function useUpdateSettings(): UseMutationResult<InstanceSettings, Error, SettingsPatch> {
  const api = useApi()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (patch: SettingsPatch) => api.updateSettings(patch),
    onSuccess: (settings) => queryClient.setQueryData(queryKeys.settings, settings),
  })
}

/** `POST /api/settings/test-email`, to the address given. */
export function useSendTestEmail(): UseMutationResult<EmailTest, Error, string> {
  const api = useApi()
  return useMutation({ mutationFn: (to: string) => api.sendTestEmail(to) })
}
