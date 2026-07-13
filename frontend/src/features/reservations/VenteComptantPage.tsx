import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import { useHotel } from '../../app/HotelContext'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import { FolioBody } from './FolioBody'
import { useCloturerFolioComptant, useFoliosComptant, useOpenFolioComptant } from './api'

export function VenteComptantPage() {
  const { currentHotelId } = useHotel()
  const { data: folios = [], isLoading } = useFoliosComptant(currentHotelId)
  const openFolio = useOpenFolioComptant()
  const cloturerFolio = useCloturerFolioComptant()
  const [error, setError] = useState<string | null>(null)
  const [clientNom, setClientNom] = useState('')
  const [selectedId, setSelectedId] = useState<number | null>(null)

  const selected = folios.find((f) => f.id === selectedId) ?? null

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleOpen = (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    void runAction(async () => {
      const folio = await openFolio.mutateAsync({ hotel: currentHotelId, client_nom: clientNom })
      setClientNom('')
      setSelectedId(folio.id)
    })
  }

  const handleCloturer = () => {
    if (!selected) return
    void runAction(async () => {
      await cloturerFolio.mutateAsync(selected.id)
    })
  }

  if (isLoading) return <p className="text-slate-500">Chargement des ventes comptant…</p>

  return (
    <div>
      <PageHeader title="Vente comptant" subtitle="Ventes hors séjour pour un client de passage" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
        <div className="space-y-6">
        {error && <p className="mb-3 text-sm text-red-600">{error}</p>}
        <Card>
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
              <th className="px-3 py-2">Client</th>
              <th className="px-3 py-2">Ouverte à</th>
              <th className="px-3 py-2">Statut</th>
              <th className="px-3 py-2">Solde</th>
              <th className="px-3 py-2" />
            </tr>
          </thead>
          <tbody>
            {folios.map((folio) => (
              <tr key={folio.id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="px-3 py-2">{folio.client_nom || `Folio #${folio.id}`}</td>
                <td className="px-3 py-2">{new Date(folio.ouvert_at).toLocaleString()}</td>
                <td className="px-3 py-2">{folio.statut}</td>
                <td className="px-3 py-2">{folio.solde}</td>
                <td className="px-3 py-2 text-right">
                  <button
                    onClick={() => setSelectedId(folio.id)}
                    className="rounded bg-slate-100 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-200"
                  >
                    Ouvrir
                  </button>
                </td>
              </tr>
            ))}
            {folios.length === 0 && (
              <tr>
                <td colSpan={5} className="px-3 py-4 text-center text-slate-400">
                  Aucune vente comptant.
                </td>
              </tr>
            )}
          </tbody>
        </table>
        </Card>

        {selected && (
          <FolioBody
            folio={selected}
            title={`Folio comptant · ${selected.client_nom}`}
            footer={
              <button
                onClick={handleCloturer}
                disabled={cloturerFolio.isPending || Number(selected.solde) > 0}
                className="w-full rounded bg-slate-800 px-3 py-2 text-sm font-medium text-white hover:bg-slate-900 disabled:opacity-50"
              >
                {Number(selected.solde) > 0 ? 'Solde à régler avant clôture' : 'Clôturer'}
              </button>
            }
          />
        )}
        </div>

        <form onSubmit={handleOpen} className="h-fit">
        <Card title="Nouvelle vente" className="space-y-3">

        <label className="block text-xs text-slate-500">Nom du client (facultatif)</label>
        <input
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={clientNom}
          onChange={(e) => setClientNom(e.target.value)}
          placeholder="Client de passage"
        />

        <button
          type="submit"
          disabled={openFolio.isPending}
          className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          Ouvrir la vente
        </button>
        </Card>
        </form>
      </div>
    </div>
  )
}
