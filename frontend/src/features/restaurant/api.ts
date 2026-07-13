import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { Commande, Plat } from '../../api/types'

export function usePlats(hotelId: number | null) {
  return useQuery({
    queryKey: ['plats', hotelId],
    queryFn: () => apiGetList<Plat>(`/restaurant/plats/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

export interface NewPlatInput {
  hotel: number
  categorie: string
  nom: string
  prix: string
}

export function useCreatePlat() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: NewPlatInput) => apiPost<Plat>('/restaurant/plats/', input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['plats'] }),
  })
}

export function useCommandes(hotelId: number | null, statut?: string) {
  return useQuery({
    queryKey: ['commandes', hotelId, statut],
    queryFn: () =>
      apiGetList<Commande>(
        `/restaurant/commandes/?hotel=${hotelId}${statut ? `&statut=${statut}` : ''}`,
      ),
    enabled: hotelId !== null,
  })
}

function invalidateCommandeQueries(queryClient: ReturnType<typeof useQueryClient>) {
  queryClient.invalidateQueries({ queryKey: ['commandes'] })
  queryClient.invalidateQueries({ queryKey: ['folio'] })
}

export function useOuvrirCommande() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ hotel, folio, table }: { hotel: number; folio: number; table?: string }) =>
      apiPost<Commande>('/restaurant/commandes/', { hotel, folio, table }),
    onSuccess: () => invalidateCommandeQueries(queryClient),
  })
}

export function useAjouterLigneCommande() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      commandeId,
      plat,
      quantite,
    }: {
      commandeId: number
      plat: number
      quantite: number
    }) => apiPost<Commande>(`/restaurant/commandes/${commandeId}/ajouter-ligne/`, { plat, quantite }),
    onSuccess: () => invalidateCommandeQueries(queryClient),
  })
}

export function useRetirerLigneCommande() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ commandeId, ligneId }: { commandeId: number; ligneId: number }) =>
      apiPost<Commande>(`/restaurant/commandes/${commandeId}/retirer-ligne/`, { ligne_id: ligneId }),
    onSuccess: () => invalidateCommandeQueries(queryClient),
  })
}

export function useCloturerCommande() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (commandeId: number) =>
      apiPost<Commande>(`/restaurant/commandes/${commandeId}/cloturer/`),
    onSuccess: () => invalidateCommandeQueries(queryClient),
  })
}
