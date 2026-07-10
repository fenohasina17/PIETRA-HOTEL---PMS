import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { Folio, Reservation, Sejour } from '../../api/types'

export function useReservations(hotelId: number | null, statut?: string) {
  return useQuery({
    queryKey: ['reservations', hotelId, statut],
    queryFn: () =>
      apiGetList<Reservation>(
        `/reservations/reservations/?hotel=${hotelId}${statut ? `&statut=${statut}` : ''}`,
      ),
    enabled: hotelId !== null,
  })
}

export interface NewReservationInput {
  hotel: number
  room_type: number
  date_arrivee: string
  date_depart: string
  client_nom: string
  nb_adultes?: number
  nb_enfants?: number
  client_telephone?: string
  client_email?: string
  notes?: string
}

export function useCreateReservation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: NewReservationInput) =>
      apiPost<Reservation>('/reservations/reservations/', input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['reservations'] }),
  })
}

export function useCancelReservation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (reservationId: number) =>
      apiPost<Reservation>(`/reservations/reservations/${reservationId}/cancel/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['reservations'] }),
  })
}

function invalidateStayQueries(queryClient: ReturnType<typeof useQueryClient>) {
  queryClient.invalidateQueries({ queryKey: ['rooms'] })
  queryClient.invalidateQueries({ queryKey: ['reservations'] })
  queryClient.invalidateQueries({ queryKey: ['sejours'] })
  queryClient.invalidateQueries({ queryKey: ['housekeeping-tasks'] })
}

export function useCheckInReservation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ reservationId, room }: { reservationId: number; room: number }) =>
      apiPost<Sejour>(`/reservations/reservations/${reservationId}/check-in/`, { room }),
    onSuccess: () => invalidateStayQueries(queryClient),
  })
}

export interface WalkinInput {
  room: number
  client_nom: string
  date_depart_prevue: string
  nb_adultes?: number
  nb_enfants?: number
}

export function useCheckInWalkin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: WalkinInput) => apiPost<Sejour>('/reservations/sejours/walk-in/', input),
    onSuccess: () => invalidateStayQueries(queryClient),
  })
}

export function useCheckOutSejour() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (sejourId: number) => apiPost<Sejour>(`/reservations/sejours/${sejourId}/check-out/`),
    onSuccess: () => invalidateStayQueries(queryClient),
  })
}

export function useSejourByRoom(roomId: number | null) {
  return useQuery({
    queryKey: ['sejours', 'by-room', roomId],
    queryFn: () => apiGetList<Sejour>(`/reservations/sejours/?statut=EN_COURS`),
    enabled: roomId !== null,
    select: (sejours) => sejours.find((s) => s.room === roomId) ?? null,
  })
}

export function useFolioBySejour(sejourId: number | null) {
  return useQuery({
    queryKey: ['folio', 'by-sejour', sejourId],
    queryFn: () => apiGetList<Folio>(`/reservations/folios/?sejour=${sejourId}`),
    enabled: sejourId !== null,
    select: (folios) => folios[0] ?? null,
  })
}

export function useAddFolioLine() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      folioId,
      libelle,
      montant_unitaire,
      quantite,
      type,
    }: {
      folioId: number
      libelle: string
      montant_unitaire: string
      quantite?: number
      type?: string
    }) =>
      apiPost<Folio>(`/reservations/folios/${folioId}/add-line/`, {
        libelle,
        montant_unitaire,
        quantite,
        type: type ?? 'DIVERS',
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['folio'] }),
  })
}

export function useAddPayment() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      folioId,
      montant,
      mode_paiement,
    }: {
      folioId: number
      montant: string
      mode_paiement: string
    }) => apiPost<Folio>(`/reservations/folios/${folioId}/add-payment/`, { montant, mode_paiement }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['folio'] }),
  })
}

export function useFoliosComptant(hotelId: number | null) {
  return useQuery({
    queryKey: ['folio', 'comptant', hotelId],
    queryFn: () => apiGetList<Folio>(`/reservations/folios/?hotel=${hotelId}&comptant=true`),
    enabled: hotelId !== null,
  })
}

export function useOpenFolioComptant() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ hotel, client_nom }: { hotel: number; client_nom: string }) =>
      apiPost<Folio>('/reservations/folios/comptant/', { hotel, client_nom }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['folio', 'comptant'] }),
  })
}

export function useCloturerFolioComptant() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (folioId: number) => apiPost<Folio>(`/reservations/folios/${folioId}/cloturer/`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['folio', 'comptant'] }),
  })
}
