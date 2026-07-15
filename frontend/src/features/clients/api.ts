import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGet, apiGetList, apiPatch, apiPost } from '../../api/client'
import type { Client, ClientHistorique } from '../../api/types'

export function useClients(hotelId: number | null, search?: string) {
  return useQuery({
    queryKey: ['clients', hotelId, search],
    queryFn: () =>
      apiGetList<Client>(
        `/clients/clients/?hotel=${hotelId}${search ? `&search=${encodeURIComponent(search)}` : ''}`,
      ),
    enabled: hotelId !== null,
  })
}

export interface ClientInput {
  hotel: number
  nom: string
  telephone?: string
  email?: string
  preferences?: string
  vip?: boolean
  notes?: string
}

export function useCreateClient() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: ClientInput) => apiPost<Client>('/clients/clients/', input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['clients'] }),
  })
}

export function useUpdateClient() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ clientId, ...input }: { clientId: number } & Partial<ClientInput>) =>
      apiPatch<Client>(`/clients/clients/${clientId}/`, input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['clients'] }),
  })
}

export function useClientHistorique(clientId: number | null) {
  return useQuery({
    queryKey: ['clients', 'historique', clientId],
    queryFn: () => apiGet<ClientHistorique>(`/clients/clients/${clientId}/historique/`),
    enabled: clientId !== null,
  })
}
