import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import { useHotel } from '../../app/HotelContext'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import { useClients } from '../clients/api'
import { useRoomTypes } from '../rooms/api'
import { useCreateReservation } from './api'
import { ReservationsCalendar } from './ReservationsCalendar'

function todayIso() {
  return new Date().toISOString().slice(0, 10)
}

export function ReservationsPage() {
  const { currentHotelId } = useHotel()
  const { data: roomTypes = [] } = useRoomTypes(currentHotelId)
  const createReservation = useCreateReservation()
  const [error, setError] = useState<string | null>(null)

  const [roomTypeId, setRoomTypeId] = useState('')
  const [dateArrivee, setDateArrivee] = useState(todayIso())
  const [dateDepart, setDateDepart] = useState('')
  const [clientNom, setClientNom] = useState('')
  const [clientTelephone, setClientTelephone] = useState('')
  const [clientEmail, setClientEmail] = useState('')
  const [nbAdultes, setNbAdultes] = useState(2)
  const [notes, setNotes] = useState('')

  const [clientSearch, setClientSearch] = useState('')
  const [selectedClientId, setSelectedClientId] = useState<number | null>(null)
  const { data: clientResults = [] } = useClients(
    clientSearch.length >= 2 ? currentHotelId : null, clientSearch,
  )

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
    if (!currentHotelId || !roomTypeId || !dateDepart) return
    await runAction(async () => {
      await createReservation.mutateAsync({
        hotel: currentHotelId,
        room_type: Number(roomTypeId),
        date_arrivee: dateArrivee,
        date_depart: dateDepart,
        client_nom: clientNom,
        client_telephone: clientTelephone,
        client_email: clientEmail,
        nb_adultes: nbAdultes,
        notes,
        client: selectedClientId,
      })
      setClientNom('')
      setClientTelephone('')
      setClientEmail('')
      setDateDepart('')
      setNotes('')
      setClientSearch('')
      setSelectedClientId(null)
    })
  }

  return (
    <div>
      <PageHeader title="Réservations" subtitle="Calendrier des séjours et réservations à venir" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
        <div>
          {error && <p className="mb-3 text-sm text-red-600">{error}</p>}
          <ReservationsCalendar />
        </div>

        <form onSubmit={(event) => void handleSubmit(event)} className="h-fit">
        <Card title="Nouvelle réservation" className="space-y-3">

        <label className="block text-xs text-slate-500">Client existant</label>
        <input
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={clientSearch}
          onChange={(e) => {
            setClientSearch(e.target.value)
            setSelectedClientId(null)
          }}
          placeholder="Rechercher par nom, téléphone, email…"
        />
        {clientSearch.length >= 2 && clientResults.length > 0 && !selectedClientId && (
          <ul className="max-h-32 overflow-y-auto rounded border border-slate-200 text-xs">
            {clientResults.map((c) => (
              <li key={c.id}>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedClientId(c.id)
                    setClientSearch(c.nom)
                    setClientNom(c.nom)
                    setClientTelephone(c.telephone)
                    setClientEmail(c.email)
                  }}
                  className="block w-full px-2 py-1 text-left hover:bg-slate-50"
                >
                  {c.nom} {c.vip && '⭐'} {c.telephone && `· ${c.telephone}`}
                </button>
              </li>
            ))}
          </ul>
        )}

        <label className="block text-xs text-slate-500">Client</label>
        <input
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={clientNom}
          onChange={(e) => setClientNom(e.target.value)}
          required
        />

        <label className="block text-xs text-slate-500">Téléphone</label>
        <input
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={clientTelephone}
          onChange={(e) => setClientTelephone(e.target.value)}
        />

        <label className="block text-xs text-slate-500">Email</label>
        <input
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={clientEmail}
          onChange={(e) => setClientEmail(e.target.value)}
        />

        <label className="block text-xs text-slate-500">Type de chambre</label>
        <select
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={roomTypeId}
          onChange={(e) => setRoomTypeId(e.target.value)}
          required
        >
          <option value="">— Choisir —</option>
          {roomTypes.map((rt) => (
            <option key={rt.id} value={rt.id}>
              {rt.nom} ({rt.prix_nuit} / nuit)
            </option>
          ))}
        </select>

        <div className="flex gap-2">
          <div className="flex-1">
            <label className="block text-xs text-slate-500">Arrivée</label>
            <input
              type="date"
              className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
              value={dateArrivee}
              onChange={(e) => setDateArrivee(e.target.value)}
              required
            />
          </div>
          <div className="flex-1">
            <label className="block text-xs text-slate-500">Départ</label>
            <input
              type="date"
              className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
              value={dateDepart}
              onChange={(e) => setDateDepart(e.target.value)}
              required
            />
          </div>
        </div>

        <label className="block text-xs text-slate-500">Nombre d'adultes</label>
        <input
          type="number"
          min={1}
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          value={nbAdultes}
          onChange={(e) => setNbAdultes(Number(e.target.value))}
        />

        <label className="block text-xs text-slate-500">Note</label>
        <textarea
          className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Demande spéciale, préférence..."
        />

        <button
          type="submit"
          disabled={createReservation.isPending}
          className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          Créer la réservation
        </button>
        </Card>
        </form>
      </div>
    </div>
  )
}
