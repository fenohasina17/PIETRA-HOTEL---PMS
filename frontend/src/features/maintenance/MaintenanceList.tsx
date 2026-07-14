import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import type { TicketCategorie, TicketPriorite } from '../../api/types'
import { useAuth } from '../../app/AuthContext'
import { useHotel } from '../../app/HotelContext'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import { useRooms } from '../rooms/api'
import { useCloseTicket, useCreateTicket, useMaintenanceTickets } from './api'

const CATEGORIES: TicketCategorie[] = ['PLOMBERIE', 'ELEC', 'CLIM', 'MOBILIER', 'INFORMATIQUE', 'AUTRE']
const PRIORITES: TicketPriorite[] = ['BASSE', 'NORMALE', 'HAUTE', 'URGENTE']
const CAN_CLOSE_TICKET = ['TECHNICIEN', 'ADMIN', 'DIRECTION']

export function MaintenanceList() {
  const { user } = useAuth()
  const canClose = user ? CAN_CLOSE_TICKET.includes(user.role) : false
  const { currentHotelId } = useHotel()
  const { data: tickets = [], isLoading } = useMaintenanceTickets(currentHotelId)
  const { data: rooms = [] } = useRooms(currentHotelId)
  const createTicket = useCreateTicket()
  const closeTicket = useCloseTicket()
  const [error, setError] = useState<string | null>(null)

  const [roomId, setRoomId] = useState('')
  const [zone, setZone] = useState('')
  const [categorie, setCategorie] = useState<TicketCategorie>('AUTRE')
  const [priorite, setPriorite] = useState<TicketPriorite>('NORMALE')
  const [bloqueVente, setBloqueVente] = useState(false)
  const [description, setDescription] = useState('')

  const roomById = useMemo(() => new Map(rooms.map((r) => [r.id, r])), [rooms])

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    await runAction(async () => {
      await createTicket.mutateAsync({
        hotel: currentHotelId,
        room: roomId ? Number(roomId) : null,
        zone: roomId ? '' : zone,
        categorie,
        priorite,
        bloque_vente: bloqueVente,
        description,
      })
      setRoomId('')
      setZone('')
      setDescription('')
      setBloqueVente(false)
    })
  }

  if (isLoading) return <p className="text-slate-500">Chargement des tickets de maintenance…</p>

  return (
    <div>
      <PageHeader title="Maintenance" subtitle="Tickets de maintenance et interventions" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
        <Card>
        {error && <p className="mb-3 text-sm text-red-600">{error}</p>}
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
              <th className="px-3 py-2">Cible</th>
              <th className="px-3 py-2">Catégorie</th>
              <th className="px-3 py-2">Priorité</th>
              <th className="px-3 py-2">Statut</th>
              <th className="px-3 py-2">Bloque vente</th>
              <th className="px-3 py-2" />
            </tr>
          </thead>
          <tbody>
            {tickets.map((ticket) => (
              <tr key={ticket.id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="px-3 py-2">
                  {ticket.room ? `Ch. ${roomById.get(ticket.room)?.numero ?? ticket.room}` : ticket.zone || '—'}
                </td>
                <td className="px-3 py-2">{ticket.categorie}</td>
                <td className="px-3 py-2">{ticket.priorite}</td>
                <td className="px-3 py-2">{ticket.statut}</td>
                <td className="px-3 py-2">{ticket.bloque_vente ? 'Oui' : 'Non'}</td>
                <td className="px-3 py-2 text-right">
                  {ticket.statut !== 'CLOS' && canClose && (
                    <button
                      onClick={() => void runAction(() => closeTicket.mutateAsync(ticket.id))}
                      disabled={closeTicket.isPending}
                      className="rounded bg-emerald-600 px-2 py-1 text-xs font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                    >
                      Clôturer
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {tickets.length === 0 && (
              <tr>
                <td colSpan={6} className="px-3 py-4 text-center text-slate-400">
                  Aucun ticket de maintenance.
                </td>
              </tr>
            )}
          </tbody>
        </table>
        </Card>

        <form onSubmit={(event) => void handleSubmit(event)} className="h-fit">
        <Card title="Nouveau ticket" className="space-y-3">

        <label className="block text-xs text-slate-500">Chambre (optionnel)</label>
        <select
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={roomId}
          onChange={(e) => setRoomId(e.target.value)}
        >
          <option value="">— Espace commun —</option>
          {rooms.map((room) => (
            <option key={room.id} value={room.id}>
              Ch. {room.numero}
            </option>
          ))}
        </select>

        {!roomId && (
          <>
            <label className="block text-xs text-slate-500">Zone</label>
            <input
              className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
              value={zone}
              onChange={(e) => setZone(e.target.value)}
              placeholder="Ex: Piscine, Hall..."
            />
          </>
        )}

        <label className="block text-xs text-slate-500">Catégorie</label>
        <select
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={categorie}
          onChange={(e) => setCategorie(e.target.value as TicketCategorie)}
        >
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <label className="block text-xs text-slate-500">Priorité</label>
        <select
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={priorite}
          onChange={(e) => setPriorite(e.target.value as TicketPriorite)}
        >
          {PRIORITES.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>

        <label className="flex items-center gap-2 text-xs text-slate-500">
          <input type="checkbox" checked={bloqueVente} onChange={(e) => setBloqueVente(e.target.checked)} />
          Bloque la vente de la chambre (passe en hors-service)
        </label>

        <label className="block text-xs text-slate-500">Description</label>
        <textarea
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          rows={3}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />

        <button
          type="submit"
          disabled={createTicket.isPending}
          className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          Créer le ticket
        </button>
        </Card>
        </form>
      </div>
    </div>
  )
}
