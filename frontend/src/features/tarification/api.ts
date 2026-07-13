import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { Saison } from '../../api/types'

export function useSaisons(hotelId: number | null) {
  return useQuery({
    queryKey: ['saisons', hotelId],
    queryFn: () => apiGetList<Saison>(`/rooms/saisons/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

export interface NewSaisonInput {
  hotel: number
  nom: string
  date_debut: string
  date_fin: string
}

export function useCreateSaison() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: NewSaisonInput) => apiPost<Saison>('/rooms/saisons/', input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['saisons'] }),
  })
}

export function useDefinirTarif() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      saisonId,
      roomType,
      prixNuit,
    }: {
      saisonId: number
      roomType: number
      prixNuit: string
    }) =>
      apiPost<Saison>(`/rooms/saisons/${saisonId}/definir-tarif/`, {
        room_type: roomType,
        prix_nuit: prixNuit,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['saisons'] }),
  })
}

export function useSupprimerTarif() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ saisonId, tarifId }: { saisonId: number; tarifId: number }) =>
      apiPost<Saison>(`/rooms/saisons/${saisonId}/supprimer-tarif/`, { tarif_id: tarifId }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['saisons'] }),
  })
}
