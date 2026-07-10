import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { Room, RoomType } from '../../api/types'

export function useRooms(hotelId: number | null) {
  return useQuery({
    queryKey: ['rooms', hotelId],
    queryFn: () => apiGetList<Room>(`/rooms/rooms/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

export function useRoomTypes(hotelId: number | null) {
  return useQuery({
    queryKey: ['room-types', hotelId],
    queryFn: () => apiGetList<RoomType>(`/rooms/room-types/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

function useRoomAction(action: 'check-in' | 'check-out' | 'inspect') {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ roomId, body }: { roomId: number; body?: unknown }) =>
      apiPost<Room>(`/rooms/rooms/${roomId}/${action}/`, body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rooms'] })
      queryClient.invalidateQueries({ queryKey: ['housekeeping-tasks'] })
    },
  })
}

export const useCheckIn = () => useRoomAction('check-in')
export const useCheckOut = () => useRoomAction('check-out')
export const useInspectRoom = () => useRoomAction('inspect')
