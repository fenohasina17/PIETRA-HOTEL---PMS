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
  client?: number | null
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

export function useReservationsWindow(hotelId: number | null, dateDebut: string, dateFin: string) {
  return useQuery({
    queryKey: ['reservations', 'window', hotelId, dateDebut, dateFin],
    queryFn: () =>
      apiGetList<Reservation>(
        `/reservations/reservations/?hotel=${hotelId}&date_debut=${dateDebut}&date_fin=${dateFin}`,
      ),
    enabled: hotelId !== null,
  })
}

export function useSejoursWindow(hotelId: number | null, dateDebut: string, dateFin: string) {
  return useQuery({
    queryKey: ['sejours', 'window', hotelId, dateDebut, dateFin],
    queryFn: () =>
      apiGetList<Sejour>(
        `/reservations/sejours/?hotel=${hotelId}&statut=EN_COURS&date_debut=${dateDebut}&date_fin=${dateFin}`,
      ),
    enabled: hotelId !== null,
  })
}

export interface RescheduleReservationInput {
  reservationId: number
  room: number | null
  date_arrivee: string
  date_depart: string
}

export function useRescheduleReservation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ reservationId, room, date_arrivee, date_depart }: RescheduleReservationInput) =>
      apiPost<Reservation>(`/reservations/reservations/${reservationId}/reschedule/`, {
        room,
        date_arrivee,
        date_depart,
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['reservations'] }),
  })
}

export function useRescheduleSejourDates() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ sejourId, date_depart_prevue }: { sejourId: number; date_depart_prevue: string }) =>
      apiPost<Sejour>(`/reservations/sejours/${sejourId}/reschedule/`, { date_depart_prevue }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sejours'] }),
  })
}

export function useUpdateReservationNotes() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ reservationId, notes }: { reservationId: number; notes: string }) =>
      apiPost<Reservation>(`/reservations/reservations/${reservationId}/notes/`, { notes }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['reservations'] }),
  })
}

export function useUpdateSejourNotes() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ sejourId, notes }: { sejourId: number; notes: string }) =>
      apiPost<Sejour>(`/reservations/sejours/${sejourId}/notes/`, { notes }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sejours'] }),
  })
}

export function useUpdateReservationClient() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ reservationId, client }: { reservationId: number; client: number | null }) =>
      apiPost<Reservation>(`/reservations/reservations/${reservationId}/link-client/`, { client }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['reservations'] }),
  })
}

export function useUpdateSejourClient() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ sejourId, client }: { sejourId: number; client: number | null }) =>
      apiPost<Sejour>(`/reservations/sejours/${sejourId}/link-client/`, { client }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sejours'] }),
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

export function useReassignSejourRoom() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ sejourId, room }: { sejourId: number; room: number }) =>
      apiPost<Sejour>(`/reservations/sejours/${sejourId}/reassign-room/`, { room }),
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
