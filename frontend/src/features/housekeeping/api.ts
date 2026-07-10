import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { HousekeepingTask } from '../../api/types'

export function useHousekeepingTasks(hotelId: number | null) {
  return useQuery({
    queryKey: ['housekeeping-tasks', hotelId],
    queryFn: () => apiGetList<HousekeepingTask>(`/housekeeping/tasks/?hotel=${hotelId}`),
    enabled: hotelId !== null,
  })
}

export function useAssignTask() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ taskId, assignee }: { taskId: number; assignee?: number }) =>
      apiPost<HousekeepingTask>(
        `/housekeeping/tasks/${taskId}/assign/`,
        assignee ? { assignee } : undefined,
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['housekeeping-tasks'] })
      queryClient.invalidateQueries({ queryKey: ['rooms'] })
    },
  })
}

export function useValidateTask() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (taskId: number) =>
      apiPost<HousekeepingTask>(`/housekeeping/tasks/${taskId}/validate/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['housekeeping-tasks'] })
      queryClient.invalidateQueries({ queryKey: ['rooms'] })
    },
  })
}
