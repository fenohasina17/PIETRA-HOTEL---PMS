import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import { useHotel } from '../../app/HotelContext'
import { useRoomTypes } from '../rooms/api'
import { useCancelReservation, useCreateReservation, useReservations } from './api'

const STATUT_LABEL: Record<string, string> = {
  EN_ATTENTE: 'En attente',
  CONFIRMEE: 'Confirmée',
  ARRIVEE: 'Arrivée',
  ANNULEE: 'Annulée',
  NO_SHOW: 'No-show',
}

function todayIso() {
  return new Date().toISOString().slice(0, 10)
}

export function ReservationsPage() {
  const { currentHotelId } = useHotel()
  const { data: reservations = [], isLoading } = useReservations(currentHotelId)
  const { data: roomTypes = [] } = useRoomTypes(currentHotelId)
  const createReservation = useCreateReservation()
  const cancelReservation = useCancelReservation()
  const [error, setError] = useState<string | null>(null)

  const [roomTypeId, setRoomTypeId] = useState('')
  const [dateArrivee, setDateArrivee] = useState(todayIso())
  const [dateDepart, setDateDepart] = useState('')
  const [clientNom, setClientNom] = useState('')
  const [clientTelephone, setClientTelephone] = useState('')
  const [nbAdultes, setNbAdultes] = useState(2)

  const roomTypeById = useMemo(() => new Map(roomTypes.map((rt) => [rt.id, rt])), [roomTypes])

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
        nb_adultes: nbAdultes,
      })
      setClientNom('')
      setClientTelephone('')
      setDateDepart('')
    })
  }

  if (isLoading) return <p className="text-slate-500">Chargement des réservations…</p>

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
      <div>
        <h2 className="mb-4 text-lg font-semibold text-slate-800">Réservations</h2>
        {error && <p className="mb-3 text-sm text-red-600">{error}</p>}
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-left text-slate-500">
              <th className="py-2">Client</th>
              <th className="py-2">Type</th>
              <th className="py-2">Arrivée</th>
              <th className="py-2">Départ</th>
              <th className="py-2">Statut</th>
              <th className="py-2" />
            </tr>
          </thead>
          <tbody>
            {reservations.map((reservation) => (
              <tr key={reservation.id} className="border-b border-slate-100">
                <td className="py-2">{reservation.client_nom}</td>
                <td className="py-2">{roomTypeById.get(reservation.room_type)?.nom ?? '—'}</td>
                <td className="py-2">{reservation.date_arrivee}</td>
                <td className="py-2">{reservation.date_depart}</td>
                <td className="py-2">{STATUT_LABEL[reservation.statut]}</td>
                <td className="py-2 text-right">
                  {(reservation.statut === 'CONFIRMEE' || reservation.statut === 'EN_ATTENTE') && (
                    <button
                      onClick={() =>
                        void runAction(() => cancelReservation.mutateAsync(reservation.id))
                      }
                      disabled={cancelReservation.isPending}
                      className="rounded bg-red-100 px-2 py-1 text-xs font-medium text-red-700 hover:bg-red-200 disabled:opacity-50"
                    >
                      Annuler
                    </button>
                  )}
                </td>
              </tr>
            ))}
            {reservations.length === 0 && (
              <tr>
                <td colSpan={6} className="py-4 text-center text-slate-400">
                  Aucune réservation.
                </td>
              </tr>
            )}
          </tbody>
        </table>
        <p className="mt-3 text-xs text-slate-400">
          Le check-in d'une réservation se fait depuis le tableau des chambres.
        </p>
      </div>

      <form
        onSubmit={(event) => void handleSubmit(event)}
        className="h-fit space-y-3 rounded-lg border border-slate-200 bg-white p-4"
      >
        <h3 className="text-sm font-semibold text-slate-800">Nouvelle réservation</h3>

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

        <button
          type="submit"
          disabled={createReservation.isPending}
          className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          Créer la réservation
        </button>
      </form>
    </div>
  )
}
