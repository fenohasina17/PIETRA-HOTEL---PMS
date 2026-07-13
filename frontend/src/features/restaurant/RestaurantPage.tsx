import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { apiGetList, ApiError } from '../../api/client'
import type { Folio, Sejour } from '../../api/types'
import { useHotel } from '../../app/HotelContext'
import { useOpenFolioComptant } from '../reservations/api'
import { useRooms } from '../rooms/api'
import {
  useAjouterLigneCommande,
  useCloturerCommande,
  useCommandes,
  useCreatePlat,
  useOuvrirCommande,
  usePlats,
} from './api'

const CATEGORIES = ['ENTREE', 'PLAT', 'DESSERT', 'BOISSON', 'AUTRE']

export function RestaurantPage() {
  const { currentHotelId } = useHotel()
  const { data: plats = [] } = usePlats(currentHotelId)
  const { data: rooms = [] } = useRooms(currentHotelId)
  const { data: commandes = [] } = useCommandes(currentHotelId)
  const createPlat = useCreatePlat()
  const openFolioComptant = useOpenFolioComptant()
  const ouvrirCommande = useOuvrirCommande()
  const ajouterLigne = useAjouterLigneCommande()
  const cloturerCommande = useCloturerCommande()
  const [error, setError] = useState<string | null>(null)

  const [nomPlat, setNomPlat] = useState('')
  const [categoriePlat, setCategoriePlat] = useState('PLAT')
  const [prixPlat, setPrixPlat] = useState('')

  const [typeClient, setTypeClient] = useState<'chambre' | 'passage'>('chambre')
  const [roomId, setRoomId] = useState('')
  const [clientNom, setClientNom] = useState('')
  const [table, setTable] = useState('')

  const [selectedCommandeId, setSelectedCommandeId] = useState<number | null>(null)
  const [platId, setPlatId] = useState('')
  const [quantite, setQuantite] = useState('1')

  const platById = useMemo(() => new Map(plats.map((p) => [p.id, p])), [plats])
  const roomsOccupees = rooms.filter((r) => r.occupation === 'OCCUPE')
  const selectedCommande = commandes.find((c) => c.id === selectedCommandeId) ?? null

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleCreatePlat = (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    void runAction(async () => {
      await createPlat.mutateAsync({
        hotel: currentHotelId, categorie: categoriePlat, nom: nomPlat, prix: prixPlat,
      })
      setNomPlat('')
      setPrixPlat('')
    })
  }

  const handleOuvrirCommande = (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    void runAction(async () => {
      let folioId: number
      if (typeClient === 'passage') {
        const folio = await openFolioComptant.mutateAsync({
          hotel: currentHotelId, client_nom: clientNom,
        })
        folioId = folio.id
      } else {
        const sejours = await apiGetList<Sejour>(
          `/reservations/sejours/?hotel=${currentHotelId}&statut=EN_COURS`,
        )
        const sejour = sejours.find((s) => s.room === Number(roomId))
        if (!sejour) throw new Error('Séjour introuvable pour cette chambre.')
        const folios = await apiGetList<Folio>(`/reservations/folios/?sejour=${sejour.id}`)
        if (!folios[0]) throw new Error('Folio introuvable pour ce séjour.')
        folioId = folios[0].id
      }
      const commande = await ouvrirCommande.mutateAsync({
        hotel: currentHotelId, folio: folioId, table,
      })
      setSelectedCommandeId(commande.id)
      setTable('')
      setClientNom('')
      setRoomId('')
    })
  }

  const handleAjouterLigne = () => {
    if (!selectedCommande || !platId) return
    void runAction(async () => {
      await ajouterLigne.mutateAsync({
        commandeId: selectedCommande.id, plat: Number(platId), quantite: Number(quantite),
      })
      setPlatId('')
      setQuantite('1')
    })
  }

  const handleCloturer = () => {
    if (!selectedCommande) return
    void runAction(() => cloturerCommande.mutateAsync(selectedCommande.id))
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
      <div className="space-y-8">
        {error && <p className="text-sm text-red-600">{error}</p>}

        <div>
          <h2 className="mb-4 text-lg font-semibold text-slate-800">Commandes</h2>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-slate-500">
                <th className="py-2">Table</th>
                <th className="py-2">Statut</th>
                <th className="py-2">Total</th>
                <th className="py-2" />
              </tr>
            </thead>
            <tbody>
              {commandes.map((commande) => (
                <tr key={commande.id} className="border-b border-slate-100">
                  <td className="py-2">{commande.table || `Commande #${commande.id}`}</td>
                  <td className="py-2">{commande.statut}</td>
                  <td className="py-2">{commande.total}</td>
                  <td className="py-2 text-right">
                    <button
                      onClick={() => setSelectedCommandeId(commande.id)}
                      className="rounded bg-slate-100 px-2 py-1 text-xs font-medium text-slate-700 hover:bg-slate-200"
                    >
                      Ouvrir
                    </button>
                  </td>
                </tr>
              ))}
              {commandes.length === 0 && (
                <tr>
                  <td colSpan={4} className="py-4 text-center text-slate-400">
                    Aucune commande.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {selectedCommande && (
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <h3 className="mb-2 text-sm font-semibold text-slate-800">
              {selectedCommande.table || `Commande #${selectedCommande.id}`}
            </h3>
            <ul className="mb-3 space-y-1 text-sm">
              {selectedCommande.lignes.map((ligne) => (
                <li key={ligne.id} className="flex justify-between">
                  <span>
                    {platById.get(ligne.plat)?.nom ?? ligne.plat} x{ligne.quantite}
                  </span>
                  <span>{ligne.montant_total}</span>
                </li>
              ))}
              {selectedCommande.lignes.length === 0 && (
                <li className="text-slate-400">Aucun plat pour l'instant.</li>
              )}
            </ul>
            <div className="mb-3 flex justify-between text-sm font-semibold">
              <span>Total</span>
              <span>{selectedCommande.total}</span>
            </div>

            {selectedCommande.statut === 'OUVERTE' && (
              <div className="space-y-3">
                <div className="flex gap-2">
                  <select
                    className="w-1/2 rounded border border-slate-300 px-2 py-1 text-xs"
                    value={platId}
                    onChange={(e) => setPlatId(e.target.value)}
                  >
                    <option value="">— Plat —</option>
                    {plats.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.nom} ({p.prix})
                      </option>
                    ))}
                  </select>
                  <input
                    placeholder="Qté"
                    className="w-1/4 rounded border border-slate-300 px-2 py-1 text-xs"
                    value={quantite}
                    onChange={(e) => setQuantite(e.target.value)}
                  />
                  <button
                    onClick={handleAjouterLigne}
                    disabled={ajouterLigne.isPending || !platId}
                    className="rounded bg-indigo-600 px-2 py-1 text-xs text-white disabled:opacity-50"
                  >
                    Ajouter
                  </button>
                </div>
                <button
                  onClick={handleCloturer}
                  disabled={cloturerCommande.isPending}
                  className="w-full rounded bg-slate-800 px-3 py-2 text-sm font-medium text-white hover:bg-slate-900 disabled:opacity-50"
                >
                  Clôturer (facturer sur le folio)
                </button>
              </div>
            )}
          </div>
        )}

        <div>
          <h2 className="mb-4 text-lg font-semibold text-slate-800">Menu</h2>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-slate-500">
                <th className="py-2">Nom</th>
                <th className="py-2">Catégorie</th>
                <th className="py-2">Prix</th>
              </tr>
            </thead>
            <tbody>
              {plats.map((p) => (
                <tr key={p.id} className="border-b border-slate-100">
                  <td className="py-2">{p.nom}</td>
                  <td className="py-2">{p.categorie}</td>
                  <td className="py-2">{p.prix}</td>
                </tr>
              ))}
              {plats.length === 0 && (
                <tr>
                  <td colSpan={3} className="py-4 text-center text-slate-400">
                    Aucun plat.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="space-y-6">
        <form
          onSubmit={handleOuvrirCommande}
          className="space-y-3 rounded-lg border border-slate-200 bg-white p-4"
        >
          <h3 className="text-sm font-semibold text-slate-800">Nouvelle commande</h3>

          <div className="flex gap-3 text-xs text-slate-600">
            <label className="flex items-center gap-1">
              <input
                type="radio"
                checked={typeClient === 'chambre'}
                onChange={() => setTypeClient('chambre')}
              />
              Chambre
            </label>
            <label className="flex items-center gap-1">
              <input
                type="radio"
                checked={typeClient === 'passage'}
                onChange={() => setTypeClient('passage')}
              />
              Client de passage
            </label>
          </div>

          {typeClient === 'chambre' ? (
            <select
              className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
              value={roomId}
              onChange={(e) => setRoomId(e.target.value)}
              required
            >
              <option value="">— Chambre occupée —</option>
              {roomsOccupees.map((r) => (
                <option key={r.id} value={r.id}>
                  Ch. {r.numero}
                </option>
              ))}
            </select>
          ) : (
            <input
              className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
              value={clientNom}
              onChange={(e) => setClientNom(e.target.value)}
              placeholder="Nom du client"
              required
            />
          )}

          <label className="block text-xs text-slate-500">Table (optionnel)</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={table}
            onChange={(e) => setTable(e.target.value)}
            placeholder="Table 5"
          />

          <button
            type="submit"
            disabled={ouvrirCommande.isPending}
            className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            Ouvrir la commande
          </button>
        </form>

        <form
          onSubmit={handleCreatePlat}
          className="space-y-3 rounded-lg border border-slate-200 bg-white p-4"
        >
          <h3 className="text-sm font-semibold text-slate-800">Nouveau plat</h3>

          <label className="block text-xs text-slate-500">Nom</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={nomPlat}
            onChange={(e) => setNomPlat(e.target.value)}
            required
          />

          <label className="block text-xs text-slate-500">Catégorie</label>
          <select
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={categoriePlat}
            onChange={(e) => setCategoriePlat(e.target.value)}
          >
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <label className="block text-xs text-slate-500">Prix</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={prixPlat}
            onChange={(e) => setPrixPlat(e.target.value)}
            required
          />

          <button
            type="submit"
            disabled={createPlat.isPending}
            className="w-full rounded bg-slate-700 px-3 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
          >
            Créer le plat
          </button>
        </form>
      </div>
    </div>
  )
}
