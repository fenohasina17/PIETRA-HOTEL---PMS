import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import { useAuth } from '../../app/AuthContext'
import { useHotel } from '../../app/HotelContext'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import { useRoomTypes } from '../rooms/api'
import { useCreateSaison, useDefinirTarif, useSaisons, useSupprimerTarif } from './api'

const CAN_MANAGE_CATALOG = ['ADMIN', 'DIRECTION']

export function TarificationPage() {
  const { user } = useAuth()
  const canManage = user ? CAN_MANAGE_CATALOG.includes(user.role) : false
  const { currentHotelId } = useHotel()
  const { data: roomTypes = [] } = useRoomTypes(currentHotelId)
  const { data: saisons = [], isLoading } = useSaisons(currentHotelId)
  const createSaison = useCreateSaison()
  const definirTarif = useDefinirTarif()
  const supprimerTarif = useSupprimerTarif()
  const [error, setError] = useState<string | null>(null)

  const [nom, setNom] = useState('')
  const [dateDebut, setDateDebut] = useState('')
  const [dateFin, setDateFin] = useState('')
  const [nouveauTarif, setNouveauTarif] = useState<Record<number, { roomType: string; prix: string }>>(
    {},
  )

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleCreateSaison = (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    void runAction(async () => {
      await createSaison.mutateAsync({
        hotel: currentHotelId, nom, date_debut: dateDebut, date_fin: dateFin,
      })
      setNom('')
      setDateDebut('')
      setDateFin('')
    })
  }

  const handleDefinirTarif = (saisonId: number) => {
    const input = nouveauTarif[saisonId]
    if (!input?.roomType || !input.prix) return
    void runAction(async () => {
      await definirTarif.mutateAsync({
        saisonId, roomType: Number(input.roomType), prixNuit: input.prix,
      })
      setNouveauTarif((prev) => ({ ...prev, [saisonId]: { roomType: '', prix: '' } }))
    })
  }

  if (isLoading) return <p className="text-slate-500">Chargement de la tarification…</p>

  return (
    <div>
      <PageHeader title="Tarification saisonnière" subtitle="Prix de base et surcouches par saison" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
        <div className="space-y-4">
        {error && <p className="mb-3 text-sm text-red-600">{error}</p>}

        <Card title="Prix de base par type de chambre">
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
              <th className="px-3 py-2">Type de chambre</th>
              <th className="px-3 py-2">Prix de base / nuit</th>
            </tr>
          </thead>
          <tbody>
            {roomTypes.map((rt) => (
              <tr key={rt.id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="px-3 py-2">{rt.nom}</td>
                <td className="px-3 py-2">{rt.prix_nuit}</td>
              </tr>
            ))}
          </tbody>
        </table>
        </Card>

        <div className="space-y-4">
          {saisons.map((saison) => (
            <Card
              key={saison.id}
              title={saison.nom}
            >
              <p className="-mt-2 mb-3 text-xs text-slate-400">
                {saison.date_debut} → {saison.date_fin}
              </p>

              <table className="w-full border-collapse text-sm">
                <thead>
                  <tr className="text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                    <th className="py-1">Type de chambre</th>
                    <th className="py-1">Prix / nuit</th>
                    <th className="py-1" />
                  </tr>
                </thead>
                <tbody>
                  {saison.tarifs.map((tarif) => (
                    <tr key={tarif.id} className="border-t border-slate-100">
                      <td className="py-1">{tarif.room_type_nom}</td>
                      <td className="py-1">{tarif.prix_nuit}</td>
                      <td className="py-1 text-right">
                        {canManage && (
                          <button
                            onClick={() =>
                              void runAction(() =>
                                supprimerTarif.mutateAsync({ saisonId: saison.id, tarifId: tarif.id }),
                              )
                            }
                            className="text-xs text-red-600 hover:underline"
                          >
                            Retirer
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {saison.tarifs.length === 0 && (
                    <tr>
                      <td colSpan={3} className="py-2 text-center text-slate-400">
                        Aucun tarif spécifique — prix de base appliqué.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>

              {canManage && (
                <div className="mt-3 flex gap-2">
                  <select
                    className="flex-1 rounded border border-slate-300 px-2 py-1 text-xs"
                    value={nouveauTarif[saison.id]?.roomType ?? ''}
                    onChange={(e) =>
                      setNouveauTarif((prev) => ({
                        ...prev,
                        [saison.id]: { roomType: e.target.value, prix: prev[saison.id]?.prix ?? '' },
                      }))
                    }
                  >
                    <option value="">Type de chambre…</option>
                    {roomTypes.map((rt) => (
                      <option key={rt.id} value={rt.id}>
                        {rt.nom}
                      </option>
                    ))}
                  </select>
                  <input
                    className="w-24 rounded border border-slate-300 px-2 py-1 text-xs"
                    placeholder="Prix"
                    value={nouveauTarif[saison.id]?.prix ?? ''}
                    onChange={(e) =>
                      setNouveauTarif((prev) => ({
                        ...prev,
                        [saison.id]: { roomType: prev[saison.id]?.roomType ?? '', prix: e.target.value },
                      }))
                    }
                  />
                  <button
                    onClick={() => handleDefinirTarif(saison.id)}
                    disabled={definirTarif.isPending}
                    className="rounded bg-slate-700 px-2 py-1 text-xs font-medium text-white disabled:opacity-50"
                  >
                    Définir
                  </button>
                </div>
              )}
            </Card>
          ))}
          {saisons.length === 0 && <p className="text-sm text-slate-400">Aucune saison définie.</p>}
        </div>
        </div>

        {canManage && (
          <form onSubmit={handleCreateSaison} className="h-fit">
          <Card title="Nouvelle saison" className="space-y-3">

          <label className="block text-xs text-slate-500">Nom</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={nom}
            onChange={(e) => setNom(e.target.value)}
            required
          />

          <label className="block text-xs text-slate-500">Date de début</label>
          <input
            type="date"
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={dateDebut}
            onChange={(e) => setDateDebut(e.target.value)}
            required
          />

          <label className="block text-xs text-slate-500">Date de fin</label>
          <input
            type="date"
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={dateFin}
            onChange={(e) => setDateFin(e.target.value)}
            required
          />

          <button
            type="submit"
            disabled={createSaison.isPending}
            className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            Créer la saison
          </button>
          </Card>
          </form>
        )}
      </div>
    </div>
  )
}
