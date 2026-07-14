import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { AssistanceRequest } from '../../api/types'

export function useAssistanceRequestsBySejour(sejourId: number | null) {
  return useQuery({
    queryKey: ['assistance-requests', 'by-sejour', sejourId],
    queryFn: () => apiGetList<AssistanceRequest>(`/assistance/requests/?sejour=${sejourId}`),
    enabled: sejourId !== null,
  })
}

export function useCreateAssistanceRequest() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ sejourId, description }: { sejourId: number; description: string }) =>
      apiPost<AssistanceRequest>('/assistance/requests/', { sejour: sejourId, description }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['assistance-requests'] }),
  })
}

export function useStartAssistanceRequest() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (requestId: number) =>
      apiPost<AssistanceRequest>(`/assistance/requests/${requestId}/start/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['assistance-requests'] }),
  })
}

export function useCompleteAssistanceRequest() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (requestId: number) =>
      apiPost<AssistanceRequest>(`/assistance/requests/${requestId}/complete/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['assistance-requests'] }),
  })
}
