import { useMemo, useState } from 'react'
import { ApiError } from '../../api/client'
import type { Room } from '../../api/types'
import { useAuth } from '../../app/AuthContext'
import { useHotel } from '../../app/HotelContext'
import { useCheckIn, useCheckOut, useInspectRoom, useRooms } from './api'
import {
  DISPONIBILITE_LABEL,
  OCCUPATION_BORDER,
  OCCUPATION_LABEL,
  PROPRETE_BG,
  PROPRETE_LABEL,
} from './roomVisuals'

const CAN_RECEPTION = ['RECEPTION', 'ADMIN', 'DIRECTION']
const CAN_HOUSEKEEPING = ['GOUVERNANTE', 'ADMIN', 'DIRECTION']

export function RoomBoard() {
  const { user } = useAuth()
  const { currentHotelId } = useHotel()
  const { data: rooms = [], isLoading } = useRooms(currentHotelId)
  const [selectedRoomId, setSelectedRoomId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const checkIn = useCheckIn()
  const checkOut = useCheckOut()
  const inspect = useInspectRoom()

  const byFloor = useMemo(() => {
    const groups = new Map<string, Room[]>()
    for (const room of rooms) {
      const key = room.etage || '—'
      groups.set(key, [...(groups.get(key) ?? []), room])
    }
    return [...groups.entries()].sort(([a], [b]) => a.localeCompare(b))
  }, [rooms])

  const selectedRoom = rooms.find((r) => r.id === selectedRoomId) ?? null
  const canReception = user ? CAN_RECEPTION.includes(user.role) : false
  const canHousekeeping = user ? CAN_HOUSEKEEPING.includes(user.role) : false

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : "Une erreur est survenue.")
    }
  }

  if (isLoading) return <p className="text-slate-500">Chargement des chambres…</p>

  return (
    <div className="flex gap-6">
      <div className="flex-1 space-y-6">
        {byFloor.map(([etage, floorRooms]) => (
          <div key={etage}>
            <h2 className="mb-2 text-sm font-semibold text-slate-500">Étage {etage}</h2>
            <div className="flex flex-wrap gap-3">
              {floorRooms.map((room) => (
                <button
                  key={room.id}
                  onClick={() => setSelectedRoomId(room.id)}
                  className={`relative h-20 w-24 rounded-md border-2 text-left ${PROPRETE_BG[room.proprete]} ${OCCUPATION_BORDER[room.occupation]} ${
                    selectedRoomId === room.id ? 'ring-2 ring-offset-1 ring-indigo-500' : ''
                  }`}
                >
                  <span className="absolute left-2 top-1 text-sm font-semibold text-slate-800">
                    {room.numero}
                  </span>
                  {room.disponibilite !== 'EN_SERVICE' && (
                    <span
                      title={DISPONIBILITE_LABEL[room.disponibilite]}
                      className="absolute right-1 top-1 h-2.5 w-2.5 rounded-full bg-red-600"
                    />
                  )}
                  <span className="absolute bottom-1 left-2 text-[11px] text-slate-500">
                    {room.room_type_nom}
                  </span>
                </button>
              ))}
            </div>
          </div>
        ))}
        {rooms.length === 0 && <p className="text-slate-500">Aucune chambre pour cet hôtel.</p>}
      </div>

      {selectedRoom && (
        <aside className="w-72 shrink-0 rounded-lg border border-slate-200 bg-white p-4">
          <h3 className="mb-3 text-base font-semibold text-slate-800">
            Chambre {selectedRoom.numero}
          </h3>
          <dl className="mb-4 space-y-1 text-sm">
            <div className="flex justify-between">
              <dt className="text-slate-500">Type</dt>
              <dd>{selectedRoom.room_type_nom}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Occupation</dt>
              <dd>{OCCUPATION_LABEL[selectedRoom.occupation]}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Propreté</dt>
              <dd>{PROPRETE_LABEL[selectedRoom.proprete]}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Disponibilité</dt>
              <dd>{DISPONIBILITE_LABEL[selectedRoom.disponibilite]}</dd>
            </div>
          </dl>

          {error && <p className="mb-3 text-sm text-red-600">{error}</p>}

          <div className="space-y-2">
            {canReception && selectedRoom.est_attribuable && (
              <button
                onClick={() => void runAction(() => checkIn.mutateAsync({ roomId: selectedRoom.id }))}
                disabled={checkIn.isPending}
                className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                Check-in
              </button>
            )}
            {canReception &&
              (selectedRoom.occupation === 'OCCUPE' || selectedRoom.occupation === 'DEPART_PREVU') && (
                <button
                  onClick={() => void runAction(() => checkOut.mutateAsync({ roomId: selectedRoom.id }))}
                  disabled={checkOut.isPending}
                  className="w-full rounded bg-slate-700 px-3 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  Check-out
                </button>
              )}
            {canHousekeeping && selectedRoom.proprete === 'PROPRE' && (
              <div className="flex gap-2">
                <button
                  onClick={() =>
                    void runAction(() =>
                      inspect.mutateAsync({ roomId: selectedRoom.id, body: { approved: true } }),
                    )
                  }
                  disabled={inspect.isPending}
                  className="flex-1 rounded bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
                >
                  Valider (inspectée)
                </button>
                <button
                  onClick={() =>
                    void runAction(() =>
                      inspect.mutateAsync({ roomId: selectedRoom.id, body: { approved: false } }),
                    )
                  }
                  disabled={inspect.isPending}
                  className="flex-1 rounded bg-red-100 px-3 py-2 text-sm font-medium text-red-700 hover:bg-red-200 disabled:opacity-50"
                >
                  Refuser
                </button>
              </div>
            )}
          </div>
        </aside>
      )}
    </div>
  )
}
