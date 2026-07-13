import { useMemo, useState } from 'react'
import { ApiError } from '../../api/client'
import { useAuth } from '../../app/AuthContext'
import { useHotel } from '../../app/HotelContext'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import { useRooms } from '../rooms/api'
import { useAssignTask, useHousekeepingTasks, useValidateTask } from './api'

const TYPE_LABEL: Record<string, string> = {
  BLANC: 'Blanc (départ)',
  RECOUCHE: 'Recouche',
  REFRESH: 'Refresh (travaux)',
}

const STATUT_LABEL: Record<string, string> = {
  A_FAIRE: 'À faire',
  EN_COURS: 'En cours',
  TERMINEE: 'Terminée',
  CONTROLEE: 'Contrôlée',
}

export function HousekeepingList() {
  const { user } = useAuth()
  const { currentHotelId } = useHotel()
  const { data: tasks = [], isLoading } = useHousekeepingTasks(currentHotelId)
  const { data: rooms = [] } = useRooms(currentHotelId)
  const [error, setError] = useState<string | null>(null)

  const assign = useAssignTask()
  const validate = useValidateTask()

  const roomByid = useMemo(() => new Map(rooms.map((r) => [r.id, r])), [rooms])
  const canManage = user ? ['GOUVERNANTE', 'ADMIN', 'DIRECTION'].includes(user.role) : false

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  if (isLoading) return <p className="text-slate-500">Chargement des tâches de ménage…</p>

  return (
    <div>
      <PageHeader title="Ménage" subtitle="Tâches de ménage à assigner et valider" />
      {error && <p className="mb-3 text-sm text-red-600">{error}</p>}
      <Card>
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
            <th className="px-3 py-2">Chambre</th>
            <th className="px-3 py-2">Date</th>
            <th className="px-3 py-2">Type</th>
            <th className="px-3 py-2">Statut</th>
            <th className="px-3 py-2">Durée est.</th>
            <th className="px-3 py-2" />
          </tr>
        </thead>
        <tbody>
          {tasks.map((task) => (
            <tr key={task.id} className="border-b border-slate-100 hover:bg-slate-50">
              <td className="px-3 py-2">{roomByid.get(task.room)?.numero ?? task.room}</td>
              <td className="px-3 py-2">{task.date}</td>
              <td className="px-3 py-2">{TYPE_LABEL[task.type]}</td>
              <td className="px-3 py-2">{STATUT_LABEL[task.statut]}</td>
              <td className="px-3 py-2">{task.duree_estimee_min} min</td>
              <td className="px-3 py-2 text-right">
                {canManage && task.statut === 'A_FAIRE' && (
                  <button
                    onClick={() => void runAction(() => assign.mutateAsync({ taskId: task.id }))}
                    disabled={assign.isPending}
                    className="rounded bg-indigo-600 px-2 py-1 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                  >
                    S'assigner
                  </button>
                )}
                {canManage && task.statut === 'EN_COURS' && (
                  <button
                    onClick={() => void runAction(() => validate.mutateAsync(task.id))}
                    disabled={validate.isPending}
                    className="rounded bg-emerald-600 px-2 py-1 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                  >
                    Valider
                  </button>
                )}
              </td>
            </tr>
          ))}
          {tasks.length === 0 && (
            <tr>
              <td colSpan={6} className="px-3 py-4 text-center text-slate-400">
                Aucune tâche de ménage.
              </td>
            </tr>
          )}
        </tbody>
      </table>
      </Card>
    </div>
  )
}
