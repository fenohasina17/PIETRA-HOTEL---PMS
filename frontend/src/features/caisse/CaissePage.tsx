import { useState } from 'react'
import { ApiError } from '../../api/client'
import type { SessionCaisse } from '../../api/types'
import { useHotel } from '../../app/HotelContext'
import { useCloseSession, useMySessionCaisse, useOpenSession } from './api'

const MODE_LABEL: Record<string, string> = {
  ESPECES: 'Espèces',
  CARTE: 'Carte bancaire',
  MOBILE_MONEY: 'Mobile money',
  VIREMENT: 'Virement',
  AUTRE: 'Autre',
}

export function CaissePage() {
  const { currentHotelId } = useHotel()
  const { data: session, isLoading } = useMySessionCaisse()
  const openSession = useOpenSession()
  const closeSession = useCloseSession()
  const [error, setError] = useState<string | null>(null)
  const [fondOuverture, setFondOuverture] = useState('0')
  const [fondCloture, setFondCloture] = useState('')
  const [lastClosed, setLastClosed] = useState<SessionCaisse | null>(null)

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleOpen = () =>
    runAction(async () => {
      if (!currentHotelId) return
      await openSession.mutateAsync({ hotel: currentHotelId, fond_ouverture: fondOuverture })
      setLastClosed(null)
    })

  const handleClose = () =>
    runAction(async () => {
      if (!session) return
      const closed = await closeSession.mutateAsync({
        sessionId: session.id,
        fond_cloture_declare: fondCloture,
      })
      setLastClosed(closed)
      setFondCloture('')
    })

  if (isLoading) return <p className="text-slate-500">Chargement de la caisse…</p>

  return (
    <div className="max-w-md">
      <h2 className="mb-4 text-lg font-semibold text-slate-800">Caisse</h2>
      {error && <p className="mb-3 text-sm text-red-600">{error}</p>}

      {!session && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <p className="mb-3 text-sm text-slate-600">Aucune session de caisse ouverte.</p>
          <label className="block text-xs text-slate-500">Fond de caisse à l'ouverture</label>
          <input
            className="mb-3 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={fondOuverture}
            onChange={(e) => setFondOuverture(e.target.value)}
          />
          <button
            onClick={() => void handleOpen()}
            disabled={openSession.isPending}
            className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            Ouvrir la caisse
          </button>

          {lastClosed && (
            <div className="mt-4 rounded border border-slate-200 bg-slate-50 p-3 text-sm">
              <p className="mb-1 font-medium text-slate-700">Dernière clôture</p>
              <div className="flex justify-between">
                <span>Fond compté</span>
                <span>{lastClosed.fond_cloture_declare}</span>
              </div>
              <div className="flex justify-between font-semibold">
                <span>Écart</span>
                <span className={Number(lastClosed.ecart) < 0 ? 'text-red-600' : 'text-emerald-600'}>
                  {lastClosed.ecart}
                </span>
              </div>
            </div>
          )}
        </div>
      )}

      {session && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <div className="mb-3 space-y-1 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-500">Fond d'ouverture</span>
              <span>{session.fond_ouverture}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Ouverte à</span>
              <span>{new Date(session.ouverte_at).toLocaleString()}</span>
            </div>
          </div>

          <h3 className="mb-1 text-sm font-semibold text-slate-800">Encaissements</h3>
          <ul className="mb-3 space-y-1 text-sm">
            {Object.entries(session.total_par_mode).map(([mode, total]) => (
              <li key={mode} className="flex justify-between">
                <span>{MODE_LABEL[mode] ?? mode}</span>
                <span>{total}</span>
              </li>
            ))}
            {Object.keys(session.total_par_mode).length === 0 && (
              <li className="text-slate-400">Aucun encaissement pour l'instant.</li>
            )}
          </ul>
          <div className="mb-4 flex justify-between text-sm font-semibold">
            <span>Total encaissé</span>
            <span>{session.total_encaisse}</span>
          </div>

          <label className="block text-xs text-slate-500">Montant compté en caisse (clôture)</label>
          <input
            className="mb-3 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={fondCloture}
            onChange={(e) => setFondCloture(e.target.value)}
          />
          <button
            onClick={() => void handleClose()}
            disabled={closeSession.isPending || !fondCloture}
            className="w-full rounded bg-slate-800 px-3 py-2 text-sm font-medium text-white hover:bg-slate-900 disabled:opacity-50"
          >
            Clôturer la caisse
          </button>
        </div>
      )}
    </div>
  )
}
