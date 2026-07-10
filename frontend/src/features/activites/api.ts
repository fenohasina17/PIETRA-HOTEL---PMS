import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { CreneauReservation, Prestation, Ressource } from '../../api/types'

export function usePrestations(hotelId: number | null) {
  return useQuery({
    queryKey: ['prestations', hotelId],
    queryFn: () => apiGetList<Prestation>(`/activites/prestations/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

export function useRessources(hotelId: number | null) {
  return useQuery({
    queryKey: ['ressources', hotelId],
    queryFn: () => apiGetList<Ressource>(`/activites/ressources/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

export function useCreneaux(hotelId: number | null) {
  return useQuery({
    queryKey: ['creneaux', hotelId],
    queryFn: () => apiGetList<CreneauReservation>(`/activites/creneaux/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

export interface NewPrestationInput {
  hotel: number
  type: string
  nom: string
  prix: string
  duree_minutes?: number
  necessite_creneau?: boolean
}

export function useCreatePrestation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: NewPrestationInput) => apiPost<Prestation>('/activites/prestations/', input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['prestations'] }),
  })
}

export interface NewRessourceInput {
  hotel: number
  nom: string
  type: string
  capacite?: number
}

export function useCreateRessource() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: NewRessourceInput) => apiPost<Ressource>('/activites/ressources/', input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ressources'] }),
  })
}

function invalidateActiviteQueries(queryClient: ReturnType<typeof useQueryClient>) {
  queryClient.invalidateQueries({ queryKey: ['creneaux'] })
  queryClient.invalidateQueries({ queryKey: ['folio'] })
}

export function useVendrePrestation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      prestationId,
      quantite,
      folio,
    }: {
      prestationId: number
      quantite: string
      folio: number
    }) => apiPost<Prestation>(`/activites/prestations/${prestationId}/vendre/`, { quantite, folio }),
    onSuccess: () => invalidateActiviteQueries(queryClient),
  })
}

export function useReserverCreneau() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      prestation,
      ressource,
      folio,
      debut,
    }: {
      prestation: number
      ressource: number
      folio: number
      debut: string
    }) => apiPost<CreneauReservation>('/activites/creneaux/', { prestation, ressource, folio, debut }),
    onSuccess: () => invalidateActiviteQueries(queryClient),
  })
}

export function useAnnulerCreneau() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (creneauId: number) =>
      apiPost<CreneauReservation>(`/activites/creneaux/${creneauId}/annuler/`),
    onSuccess: () => invalidateActiviteQueries(queryClient),
  })
}
