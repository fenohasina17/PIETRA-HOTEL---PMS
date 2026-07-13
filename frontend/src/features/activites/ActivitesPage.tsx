import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import type { ActiviteType } from '../../api/types'
import { useHotel } from '../../app/HotelContext'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import {
  useAnnulerCreneau,
  useCreatePrestation,
  useCreateRessource,
  useCreneaux,
  usePrestations,
  useRessources,
} from './api'

const TYPES: ActiviteType[] = ['PISCINE', 'SALLE_SPORT', 'SPA', 'HAMMAM', 'MASSAGE']
const TYPES_AVEC_RESSOURCE: ActiviteType[] = ['SPA', 'HAMMAM', 'MASSAGE']

export function ActivitesPage() {
  const { currentHotelId } = useHotel()
  const { data: prestations = [] } = usePrestations(currentHotelId)
  const { data: ressources = [] } = useRessources(currentHotelId)
  const { data: creneaux = [] } = useCreneaux(currentHotelId)
  const createPrestation = useCreatePrestation()
  const createRessource = useCreateRessource()
  const annulerCreneau = useAnnulerCreneau()
  const [error, setError] = useState<string | null>(null)

  const [nomPrestation, setNomPrestation] = useState('')
  const [typePrestation, setTypePrestation] = useState<ActiviteType>('PISCINE')
  const [prix, setPrix] = useState('')
  const [necessiteCreneau, setNecessiteCreneau] = useState(false)
  const [dureeMinutes, setDureeMinutes] = useState('')

  const [nomRessource, setNomRessource] = useState('')
  const [typeRessource, setTypeRessource] = useState<ActiviteType>('MASSAGE')
  const [capacite, setCapacite] = useState('1')

  const prestationById = useMemo(() => new Map(prestations.map((p) => [p.id, p])), [prestations])
  const ressourceById = useMemo(() => new Map(ressources.map((r) => [r.id, r])), [ressources])

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleCreatePrestation = (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    void runAction(async () => {
      await createPrestation.mutateAsync({
        hotel: currentHotelId,
        type: typePrestation,
        nom: nomPrestation,
        prix,
        necessite_creneau: necessiteCreneau,
        duree_minutes: dureeMinutes ? Number(dureeMinutes) : undefined,
      })
      setNomPrestation('')
      setPrix('')
      setDureeMinutes('')
      setNecessiteCreneau(false)
    })
  }

  const handleCreateRessource = (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    void runAction(async () => {
      await createRessource.mutateAsync({
        hotel: currentHotelId,
        nom: nomRessource,
        type: typeRessource,
        capacite: Number(capacite),
      })
      setNomRessource('')
      setCapacite('1')
    })
  }

  return (
    <div>
      <PageHeader title="Activités" subtitle="Piscine, salle de sport, spa, hammam, massage" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
      <div className="space-y-6">
        {error && <p className="text-sm text-red-600">{error}</p>}

        <Card title="Prestations">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Nom</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Prix</th>
                <th className="px-3 py-2">Durée</th>
                <th className="px-3 py-2">Créneau requis</th>
              </tr>
            </thead>
            <tbody>
              {prestations.map((p) => (
                <tr key={p.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-2">{p.nom}</td>
                  <td className="px-3 py-2">{p.type}</td>
                  <td className="px-3 py-2">{p.prix}</td>
                  <td className="px-3 py-2">{p.duree_minutes ? `${p.duree_minutes} min` : '—'}</td>
                  <td className="px-3 py-2">{p.necessite_creneau ? 'Oui' : 'Non'}</td>
                </tr>
              ))}
              {prestations.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-3 py-4 text-center text-slate-400">
                    Aucune prestation.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </Card>

        <Card title="Ressources">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Nom</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Capacité</th>
              </tr>
            </thead>
            <tbody>
              {ressources.map((r) => (
                <tr key={r.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-2">{r.nom}</td>
                  <td className="px-3 py-2">{r.type}</td>
                  <td className="px-3 py-2">{r.capacite}</td>
                </tr>
              ))}
              {ressources.length === 0 && (
                <tr>
                  <td colSpan={3} className="px-3 py-4 text-center text-slate-400">
                    Aucune ressource.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </Card>

        <Card title="Créneaux">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Ressource</th>
                <th className="px-3 py-2">Prestation</th>
                <th className="px-3 py-2">Début</th>
                <th className="px-3 py-2">Fin</th>
                <th className="px-3 py-2">Statut</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody>
              {creneaux.map((c) => (
                <tr key={c.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-2">{ressourceById.get(c.ressource)?.nom ?? c.ressource}</td>
                  <td className="px-3 py-2">{prestationById.get(c.prestation)?.nom ?? c.prestation}</td>
                  <td className="px-3 py-2">{new Date(c.debut).toLocaleString()}</td>
                  <td className="px-3 py-2">{new Date(c.fin).toLocaleString()}</td>
                  <td className="px-3 py-2">{c.statut}</td>
                  <td className="px-3 py-2 text-right">
                    {c.statut === 'CONFIRME' && (
                      <button
                        onClick={() => void runAction(() => annulerCreneau.mutateAsync(c.id))}
                        disabled={annulerCreneau.isPending}
                        className="rounded bg-red-100 px-2 py-1 text-xs font-medium text-red-700 hover:bg-red-200 disabled:opacity-50"
                      >
                        Annuler
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {creneaux.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-3 py-4 text-center text-slate-400">
                    Aucun créneau.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          <p className="mt-3 text-xs text-slate-400">
            La vente/réservation d'une prestation se fait depuis le folio d'une chambre occupée.
          </p>
        </Card>
      </div>

      <div className="space-y-6">
        <form onSubmit={handleCreatePrestation}>
        <Card title="Nouvelle prestation" className="space-y-3">

          <label className="block text-xs text-slate-500">Nom</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={nomPrestation}
            onChange={(e) => setNomPrestation(e.target.value)}
            required
          />

          <label className="block text-xs text-slate-500">Type</label>
          <select
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={typePrestation}
            onChange={(e) => setTypePrestation(e.target.value as ActiviteType)}
          >
            {TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>

          <label className="block text-xs text-slate-500">Prix</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={prix}
            onChange={(e) => setPrix(e.target.value)}
            required
          />

          <label className="flex items-center gap-2 text-xs text-slate-500">
            <input
              type="checkbox"
              checked={necessiteCreneau}
              onChange={(e) => setNecessiteCreneau(e.target.checked)}
            />
            Nécessite un créneau (rendez-vous)
          </label>

          {necessiteCreneau && (
            <>
              <label className="block text-xs text-slate-500">Durée (minutes)</label>
              <input
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                value={dureeMinutes}
                onChange={(e) => setDureeMinutes(e.target.value)}
                required
              />
            </>
          )}

          <button
            type="submit"
            disabled={createPrestation.isPending}
            className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            Créer la prestation
          </button>
        </Card>
        </form>

        <form onSubmit={handleCreateRessource}>
        <Card title="Nouvelle ressource" className="space-y-3">

          <label className="block text-xs text-slate-500">Nom</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={nomRessource}
            onChange={(e) => setNomRessource(e.target.value)}
            required
          />

          <label className="block text-xs text-slate-500">Type</label>
          <select
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={typeRessource}
            onChange={(e) => setTypeRessource(e.target.value as ActiviteType)}
          >
            {TYPES_AVEC_RESSOURCE.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>

          <label className="block text-xs text-slate-500">Capacité</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={capacite}
            onChange={(e) => setCapacite(e.target.value)}
            required
          />

          <button
            type="submit"
            disabled={createRessource.isPending}
            className="w-full rounded bg-slate-700 px-3 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
          >
            Créer la ressource
          </button>
        </Card>
        </form>
      </div>
      </div>
    </div>
  )
}
