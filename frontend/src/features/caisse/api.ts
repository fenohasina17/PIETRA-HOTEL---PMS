import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { SessionCaisse } from '../../api/types'
import { useAuth } from '../../app/AuthContext'

export function useMySessionCaisse() {
  const { user } = useAuth()
  return useQuery({
    queryKey: ['session-caisse', 'mine', user?.id],
    queryFn: async () => {
      const sessions = await apiGetList<SessionCaisse>(
        `/reservations/sessions-caisse/?statut=OUVERTE&caissier=${user?.id}`,
      )
      return sessions[0] ?? null
    },
    enabled: !!user,
  })
}

export function useOpenSession() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ hotel, fond_ouverture }: { hotel: number; fond_ouverture: string }) =>
      apiPost<SessionCaisse>('/reservations/sessions-caisse/', { hotel, fond_ouverture }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['session-caisse'] }),
  })
}

export function useCloseSession() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ sessionId, fond_cloture_declare }: { sessionId: number; fond_cloture_declare: string }) =>
      apiPost<SessionCaisse>(`/reservations/sessions-caisse/${sessionId}/close/`, {
        fond_cloture_declare,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['session-caisse'] }),
  })
}
