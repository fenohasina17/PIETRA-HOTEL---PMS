import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { MaintenanceTicket } from '../../api/types'

export function useMaintenanceTickets(hotelId: number | null) {
  return useQuery({
    queryKey: ['maintenance-tickets', hotelId],
    queryFn: () => apiGetList<MaintenanceTicket>(`/maintenance/tickets/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

export interface NewTicketInput {
  hotel: number
  room?: number | null
  zone?: string
  categorie: string
  priorite?: string
  bloque_vente?: boolean
  description?: string
}

export function useCreateTicket() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: NewTicketInput) =>
      apiPost<MaintenanceTicket>('/maintenance/tickets/', input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['maintenance-tickets'] })
      queryClient.invalidateQueries({ queryKey: ['rooms'] })
    },
  })
}

export function useCloseTicket() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (ticketId: number) =>
      apiPost<MaintenanceTicket>(`/maintenance/tickets/${ticketId}/close/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['maintenance-tickets'] })
      queryClient.invalidateQueries({ queryKey: ['rooms'] })
      queryClient.invalidateQueries({ queryKey: ['housekeeping-tasks'] })
    },
  })
}
