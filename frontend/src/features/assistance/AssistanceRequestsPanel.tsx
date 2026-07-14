import { useState } from 'react'
import { ApiError } from '../../api/client'
import type { AssistanceRequestStatut } from '../../api/types'
import { useSejourByRoom } from '../reservations/api'
import {
  useAssistanceRequestsBySejour,
  useCompleteAssistanceRequest,
  useCreateAssistanceRequest,
  useStartAssistanceRequest,
} from './api'

const STATUT_LABEL: Record<AssistanceRequestStatut, string> = {
  A_FAIRE: 'À faire',
  EN_COURS: 'En cours',
  TERMINEE: 'Terminée',
}

const STATUT_COLOR: Record<AssistanceRequestStatut, string> = {
  A_FAIRE: 'bg-amber-100 text-amber-700',
  EN_COURS: 'bg-blue-100 text-blue-700',
  TERMINEE: 'bg-emerald-100 text-emerald-700',
}

export function AssistanceRequestsPanel({ roomId }: { roomId: number }) {
  const { data: sejour } = useSejourByRoom(roomId)
  const { data: requests = [] } = useAssistanceRequestsBySejour(sejour?.id ?? null)
  const createRequest = useCreateAssistanceRequest()
  const startRequest = useStartAssistanceRequest()
  const completeRequest = useCompleteAssistanceRequest()
  const [description, setDescription] = useState('')
  const [error, setError] = useState<string | null>(null)

  if (!sejour) return null

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleCreate = () => {
    if (!description.trim()) return
    void runAction(async () => {
      await createRequest.mutateAsync({ sejourId: sejour.id, description })
      setDescription('')
    })
  }

  return (
    <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-3 text-sm font-semibold text-slate-800">Demandes d'assistance</h3>

      {error && <p className="mb-2 text-xs text-red-600">{error}</p>}

      <ul className="mb-3 space-y-2">
        {requests.map((r) => (
          <li key={r.id} className="rounded border border-slate-100 p-2 text-xs">
            <div className="mb-1 flex items-center justify-between">
              <span className={`rounded px-1.5 py-0.5 font-medium ${STATUT_COLOR[r.statut]}`}>
                {STATUT_LABEL[r.statut]}
              </span>
              {r.statut === 'A_FAIRE' && (
                <button
                  onClick={() => void runAction(() => startRequest.mutateAsync(r.id))}
                  disabled={startRequest.isPending}
                  className="rounded bg-slate-700 px-2 py-0.5 text-white disabled:opacity-50"
                >
                  Démarrer
                </button>
              )}
              {r.statut === 'EN_COURS' && (
                <button
                  onClick={() => void runAction(() => completeRequest.mutateAsync(r.id))}
                  disabled={completeRequest.isPending}
                  className="rounded bg-emerald-600 px-2 py-0.5 text-white disabled:opacity-50"
                >
                  Terminer
                </button>
              )}
            </div>
            <p className="text-slate-600">{r.description}</p>
          </li>
        ))}
        {requests.length === 0 && <p className="text-xs text-slate-400">Aucune demande.</p>}
      </ul>

      <div className="flex gap-2">
        <input
          className="flex-1 rounded border border-slate-300 px-2 py-1 text-xs"
          placeholder="Réveil, taxi, serviettes..."
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <button
          onClick={handleCreate}
          disabled={createRequest.isPending || !description.trim()}
          className="rounded bg-indigo-600 px-2 py-1 text-xs font-medium text-white disabled:opacity-50"
        >
          Ajouter
        </button>
      </div>
    </div>
  )
}
