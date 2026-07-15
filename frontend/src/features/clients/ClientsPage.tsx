import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import type { Client } from '../../api/types'
import { useAuth } from '../../app/AuthContext'
import { useHotel } from '../../app/HotelContext'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import { useClientHistorique, useClients, useCreateClient, useUpdateClient } from './api'

const CAN_MANAGE_CLIENTS = ['RECEPTION', 'ADMIN', 'DIRECTION']

export function ClientsPage() {
  const { user } = useAuth()
  const canManage = user ? CAN_MANAGE_CLIENTS.includes(user.role) : false
  const { currentHotelId } = useHotel()
  const [search, setSearch] = useState('')
  const { data: clients = [], isLoading } = useClients(currentHotelId, search)
  const createClient = useCreateClient()
  const updateClient = useUpdateClient()
  const [error, setError] = useState<string | null>(null)
  const [selectedClientId, setSelectedClientId] = useState<number | null>(null)
  const { data: historique } = useClientHistorique(selectedClientId)

  const [nom, setNom] = useState('')
  const [telephone, setTelephone] = useState('')
  const [email, setEmail] = useState('')
  const [vip, setVip] = useState(false)
  const [preferences, setPreferences] = useState('')
  const [notes, setNotes] = useState('')

  const selectedClient = clients.find((c) => c.id === selectedClientId) ?? null

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const resetForm = () => {
    setNom('')
    setTelephone('')
    setEmail('')
    setVip(false)
    setPreferences('')
    setNotes('')
  }

  const selectClient = (client: Client) => {
    setSelectedClientId(client.id)
    setNom(client.nom)
    setTelephone(client.telephone)
    setEmail(client.email)
    setVip(client.vip)
    setPreferences(client.preferences)
    setNotes(client.notes)
    setError(null)
  }

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    void runAction(async () => {
      const input = { hotel: currentHotelId, nom, telephone, email, vip, preferences, notes }
      if (selectedClientId) {
        await updateClient.mutateAsync({ clientId: selectedClientId, ...input })
      } else {
        await createClient.mutateAsync(input)
        resetForm()
      }
    })
  }

  if (isLoading) return <p className="text-slate-500">Chargement des clients…</p>

  return (
    <div>
      <PageHeader title="Clients" subtitle="Profils clients, préférences et historique de séjours" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
        <div className="space-y-4">
          {error && <p className="text-sm text-red-600">{error}</p>}
          <Card>
            <input
              className="mb-3 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
              placeholder="Rechercher par nom, téléphone, email…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                  <th className="px-3 py-2">Nom</th>
                  <th className="px-3 py-2">Téléphone</th>
                  <th className="px-3 py-2">Email</th>
                  <th className="px-3 py-2">VIP</th>
                </tr>
              </thead>
              <tbody>
                {clients.map((c) => (
                  <tr
                    key={c.id}
                    onClick={() => selectClient(c)}
                    className={`cursor-pointer border-b border-slate-100 hover:bg-slate-50 ${
                      selectedClientId === c.id ? 'bg-indigo-50' : ''
                    }`}
                  >
                    <td className="px-3 py-2">{c.nom}</td>
                    <td className="px-3 py-2">{c.telephone || '—'}</td>
                    <td className="px-3 py-2">{c.email || '—'}</td>
                    <td className="px-3 py-2">{c.vip ? '⭐' : ''}</td>
                  </tr>
                ))}
                {clients.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-3 py-4 text-center text-slate-400">
                      Aucun client.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </Card>

          {selectedClient && (
            <Card title={`Historique · ${selectedClient.nom}`}>
              {historique ? (
                <div className="space-y-2 text-sm">
                  {historique.reservations.map((r) => (
                    <p key={`res-${r.id}`} className="text-slate-600">
                      Réservation · {r.date_arrivee} → {r.date_depart} · {r.statut}
                    </p>
                  ))}
                  {historique.sejours.map((s) => (
                    <p key={`sej-${s.id}`} className="text-slate-600">
                      Séjour · {s.date_arrivee_reelle.slice(0, 10)} → {s.date_depart_prevue} · {s.statut}
                    </p>
                  ))}
                  {historique.reservations.length === 0 && historique.sejours.length === 0 && (
                    <p className="text-slate-400">Aucun historique pour ce client.</p>
                  )}
                </div>
              ) : (
                <p className="text-slate-400">Chargement…</p>
              )}
            </Card>
          )}
        </div>

        {canManage && (
          <form onSubmit={handleSubmit} className="h-fit">
            <Card title={selectedClientId ? 'Modifier le client' : 'Nouveau client'} className="space-y-3">
              <label className="block text-xs text-slate-500">Nom</label>
              <input
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                value={nom}
                onChange={(e) => setNom(e.target.value)}
                required
              />

              <label className="block text-xs text-slate-500">Téléphone</label>
              <input
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                value={telephone}
                onChange={(e) => setTelephone(e.target.value)}
              />

              <label className="block text-xs text-slate-500">Email</label>
              <input
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />

              <label className="flex items-center gap-2 text-xs text-slate-500">
                <input type="checkbox" checked={vip} onChange={(e) => setVip(e.target.checked)} />
                Client VIP
              </label>

              <label className="block text-xs text-slate-500">Préférences</label>
              <textarea
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                rows={2}
                value={preferences}
                onChange={(e) => setPreferences(e.target.value)}
                placeholder="Oreiller, étage, allergies..."
              />

              <label className="block text-xs text-slate-500">Notes</label>
              <textarea
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                rows={2}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />

              <div className="flex gap-2">
                <button
                  type="submit"
                  disabled={createClient.isPending || updateClient.isPending}
                  className="flex-1 rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  {selectedClientId ? 'Enregistrer' : 'Créer le client'}
                </button>
                {selectedClientId && (
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedClientId(null)
                      resetForm()
                    }}
                    className="rounded bg-slate-100 px-3 py-2 text-sm text-slate-600"
                  >
                    Annuler
                  </button>
                )}
              </div>
            </Card>
          </form>
        )}
      </div>
    </div>
  )
}
