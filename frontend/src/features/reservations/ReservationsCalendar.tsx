import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useDraggable,
  useDroppable,
  useSensor,
  useSensors,
} from '@dnd-kit/core'
import type { DragEndEvent, DragStartEvent } from '@dnd-kit/core'
import { useEffect, useState } from 'react'
import { ApiError } from '../../api/client'
import type { Reservation, Sejour } from '../../api/types'
import { useHotel } from '../../app/HotelContext'
import { useClients } from '../clients/api'
import { useRooms } from '../rooms/api'
import {
  useCancelReservation,
  useReassignSejourRoom,
  useReservationsWindow,
  useRescheduleReservation,
  useRescheduleSejourDates,
  useSejoursWindow,
  useUpdateReservationClient,
  useUpdateReservationNotes,
  useUpdateSejourClient,
  useUpdateSejourNotes,
} from './api'
import { addDays, buildDateColumns, computeBarPosition } from './calendarUtils'
import { RESERVATION_STATUT_COLOR, SEJOUR_STATUT_COLOR } from './reservationVisuals'

const COLUMNS_COUNT = 14
const DAY_WIDTH = 72
const ROOM_LABEL_WIDTH = 160
const UNASSIGNED_ROW_ID = 'row-unassigned'

type DraggedBar =
  | { kind: 'reservation'; data: Reservation }
  | { kind: 'sejour'; data: Sejour }

function todayIso() {
  return new Date().toISOString().slice(0, 10)
}

function Bar({
  id,
  colStart,
  colSpan,
  colorClass,
  label,
  disabled,
  onClick,
}: {
  id: string
  colStart: number
  colSpan: number
  colorClass: string
  label: string
  disabled: boolean
  onClick: () => void
}) {
  const { attributes, listeners, setNodeRef, transform, isDragging } = useDraggable({ id, disabled })
  return (
    <button
      ref={setNodeRef}
      {...(disabled ? {} : listeners)}
      {...(disabled ? {} : attributes)}
      onClick={onClick}
      className={`absolute top-1 truncate rounded border px-1 text-left text-xs ${colorClass} ${
        disabled ? 'cursor-default opacity-70' : 'cursor-grab'
      } ${isDragging ? 'opacity-30' : ''}`}
      style={{
        left: colStart * DAY_WIDTH,
        width: colSpan * DAY_WIDTH,
        height: 32,
        transform: transform ? `translate3d(${transform.x}px, 0, 0)` : undefined,
      }}
    >
      {label}
    </button>
  )
}

export function ReservationsCalendar() {
  const { currentHotelId } = useHotel()
  const [windowStart, setWindowStart] = useState(todayIso())
  const windowEnd = addDays(windowStart, COLUMNS_COUNT)
  const columns = buildDateColumns(windowStart, COLUMNS_COUNT)

  const { data: rooms = [] } = useRooms(currentHotelId)
  const { data: reservations = [] } = useReservationsWindow(currentHotelId, windowStart, windowEnd)
  const { data: sejours = [] } = useSejoursWindow(currentHotelId, windowStart, windowEnd)

  const rescheduleReservation = useRescheduleReservation()
  const rescheduleSejourDates = useRescheduleSejourDates()
  const reassignSejourRoom = useReassignSejourRoom()
  const cancelReservation = useCancelReservation()
  const updateReservationNotes = useUpdateReservationNotes()
  const updateSejourNotes = useUpdateSejourNotes()
  const updateReservationClient = useUpdateReservationClient()
  const updateSejourClient = useUpdateSejourClient()

  const [error, setError] = useState<string | null>(null)
  const [dragged, setDragged] = useState<DraggedBar | null>(null)
  const [selected, setSelected] = useState<DraggedBar | null>(null)
  const [newDepartDate, setNewDepartDate] = useState('')
  const [noteDraft, setNoteDraft] = useState('')
  const [clientSearch, setClientSearch] = useState('')
  const { data: clientResults = [] } = useClients(
    clientSearch.length >= 2 ? currentHotelId : null, clientSearch,
  )

  useEffect(() => {
    setNoteDraft(selected ? selected.data.notes : '')
    setClientSearch('')
  }, [selected])

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 8 } }))

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleDragStart = (event: DragStartEvent) => {
    const idStr = String(event.active.id)
    if (idStr.startsWith('bar-reservation-')) {
      const id = Number(idStr.replace('bar-reservation-', ''))
      const reservation = reservations.find((r) => r.id === id)
      if (reservation) setDragged({ kind: 'reservation', data: reservation })
    } else if (idStr.startsWith('bar-sejour-')) {
      const id = Number(idStr.replace('bar-sejour-', ''))
      const sejour = sejours.find((s) => s.id === id)
      if (sejour) setDragged({ kind: 'sejour', data: sejour })
    }
  }

  const handleDragEnd = (event: DragEndEvent) => {
    const current = dragged
    setDragged(null)
    if (!current || !event.over) return

    const overId = String(event.over.id)
    const targetRoom = overId === UNASSIGNED_ROW_ID ? null : Number(overId.replace('row-', ''))

    if (current.kind === 'sejour') {
      if (targetRoom === null || targetRoom === current.data.room) return
      void runAction(() =>
        reassignSejourRoom.mutateAsync({ sejourId: current.data.id, room: targetRoom }),
      )
      return
    }

    const daysShifted = Math.round(event.delta.x / DAY_WIDTH)
    const reservation = current.data
    const newArrivee = addDays(reservation.date_arrivee, daysShifted)
    const newDepart = addDays(reservation.date_depart, daysShifted)
    if (
      targetRoom === reservation.room &&
      newArrivee === reservation.date_arrivee &&
      newDepart === reservation.date_depart
    ) {
      return
    }
    void runAction(() =>
      rescheduleReservation.mutateAsync({
        reservationId: reservation.id,
        room: targetRoom,
        date_arrivee: newArrivee,
        date_depart: newDepart,
      }),
    )
  }

  const handleSaveDepartDate = () => {
    if (!selected || selected.kind !== 'sejour' || !newDepartDate) return
    void runAction(async () => {
      await rescheduleSejourDates.mutateAsync({
        sejourId: selected.data.id,
        date_depart_prevue: newDepartDate,
      })
      setSelected(null)
    })
  }

  const handleCancel = () => {
    if (!selected || selected.kind !== 'reservation') return
    void runAction(async () => {
      await cancelReservation.mutateAsync(selected.data.id)
      setSelected(null)
    })
  }

  const handleSaveNotes = () => {
    if (!selected) return
    void runAction(async () => {
      if (selected.kind === 'reservation') {
        await updateReservationNotes.mutateAsync({ reservationId: selected.data.id, notes: noteDraft })
      } else {
        await updateSejourNotes.mutateAsync({ sejourId: selected.data.id, notes: noteDraft })
      }
    })
  }

  const handleLinkClient = (clientId: number | null) => {
    if (!selected) return
    void runAction(async () => {
      if (selected.kind === 'reservation') {
        await updateReservationClient.mutateAsync({ reservationId: selected.data.id, client: clientId })
      } else {
        await updateSejourClient.mutateAsync({ sejourId: selected.data.id, client: clientId })
      }
      setClientSearch('')
    })
  }

  const renderRowBars = (roomId: number | null) => {
    const bars: React.ReactNode[] = []

    reservations
      .filter((r) => r.room === roomId && r.statut !== 'ARRIVEE')
      .forEach((r) => {
        const position = computeBarPosition(windowStart, COLUMNS_COUNT, r.date_arrivee, r.date_depart)
        if (!position) return
        const movable = r.statut === 'EN_ATTENTE' || r.statut === 'CONFIRMEE'
        bars.push(
          <Bar
            key={`res-${r.id}`}
            id={`bar-reservation-${r.id}`}
            colStart={position.colStart}
            colSpan={position.colSpan}
            colorClass={RESERVATION_STATUT_COLOR[r.statut]}
            label={r.client_nom}
            disabled={!movable}
            onClick={() => setSelected({ kind: 'reservation', data: r })}
          />,
        )
      })

    if (roomId !== null) {
      sejours
        .filter((s) => s.room === roomId)
        .forEach((s) => {
          const position = computeBarPosition(
            windowStart, COLUMNS_COUNT, s.date_arrivee_reelle.slice(0, 10), s.date_depart_prevue,
          )
          if (!position) return
          bars.push(
            <Bar
              key={`sej-${s.id}`}
              id={`bar-sejour-${s.id}`}
              colStart={position.colStart}
              colSpan={position.colSpan}
              colorClass={SEJOUR_STATUT_COLOR[s.statut]}
              label={s.client_nom}
              disabled={s.statut !== 'EN_COURS'}
              onClick={() => setSelected({ kind: 'sejour', data: s })}
            />,
          )
        })
    }

    return bars
  }

  return (
    <div>
      <div className="mb-3 flex items-center gap-3">
        <button
          className="rounded border border-slate-300 px-2 py-1 text-sm"
          onClick={() => setWindowStart((prev) => addDays(prev, -COLUMNS_COUNT))}
        >
          ◀ précédent
        </button>
        <button
          className="rounded border border-slate-300 px-2 py-1 text-sm"
          onClick={() => setWindowStart(todayIso())}
        >
          Aujourd'hui
        </button>
        <button
          className="rounded border border-slate-300 px-2 py-1 text-sm"
          onClick={() => setWindowStart((prev) => addDays(prev, COLUMNS_COUNT))}
        >
          suivant ▶
        </button>
        <span className="text-sm text-slate-500">
          {windowStart} → {addDays(windowStart, COLUMNS_COUNT - 1)}
        </span>
      </div>

      {error && <p className="mb-3 text-sm text-red-600">{error}</p>}

      <DndContext sensors={sensors} onDragStart={handleDragStart} onDragEnd={handleDragEnd}>
        <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <div style={{ minWidth: ROOM_LABEL_WIDTH + COLUMNS_COUNT * DAY_WIDTH }}>
            <div className="flex border-b border-slate-200 bg-slate-50 text-xs text-slate-500">
              <div style={{ width: ROOM_LABEL_WIDTH }} className="shrink-0 px-2 py-1 font-semibold">
                Chambre
              </div>
              {columns.map((date) => (
                <div key={date} style={{ width: DAY_WIDTH }} className="shrink-0 border-l border-slate-100 px-1 py-1">
                  {date.slice(5)}
                </div>
              ))}
            </div>

            <div className="relative flex border-b border-slate-100">
              <div style={{ width: ROOM_LABEL_WIDTH }} className="shrink-0 px-2 py-2 text-xs text-slate-500">
                Non attribuées
              </div>
              <RoomRowDroppableSimple id={UNASSIGNED_ROW_ID} width={COLUMNS_COUNT * DAY_WIDTH}>
                {renderRowBars(null)}
              </RoomRowDroppableSimple>
            </div>

            {rooms.map((room) => (
              <div key={room.id} className="relative flex border-b border-slate-100">
                <div style={{ width: ROOM_LABEL_WIDTH }} className="shrink-0 px-2 py-2 text-xs text-slate-700">
                  {room.numero} <span className="text-slate-400">· {room.room_type_nom}</span>
                </div>
                <RoomRowDroppableSimple id={`row-${room.id}`} width={COLUMNS_COUNT * DAY_WIDTH}>
                  {renderRowBars(room.id)}
                </RoomRowDroppableSimple>
              </div>
            ))}
          </div>
        </div>

        <DragOverlay>
          {dragged && (
            <div
              className={`rounded border px-2 py-1 text-xs shadow-lg ${
                dragged.kind === 'reservation'
                  ? RESERVATION_STATUT_COLOR[dragged.data.statut]
                  : SEJOUR_STATUT_COLOR[dragged.data.statut]
              }`}
            >
              {dragged.data.client_nom}
            </div>
          )}
        </DragOverlay>
      </DndContext>

      {selected && (
        <div className="mt-4 rounded-lg border border-slate-200 bg-white p-4">
          <div className="mb-2 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-800">
              {selected.data.client_nom} {selected.data.client_vip && '⭐ VIP'}
            </h3>
            <button className="text-xs text-slate-400" onClick={() => setSelected(null)}>
              Fermer
            </button>
          </div>

          <div className="mb-3 space-y-1">
            <label className="block text-xs text-slate-500">Client lié</label>
            <div className="flex gap-2">
              <input
                className="flex-1 rounded border border-slate-300 px-2 py-1 text-xs"
                placeholder="Rechercher un client…"
                value={clientSearch}
                onChange={(e) => setClientSearch(e.target.value)}
              />
              {selected.data.client && (
                <button
                  onClick={() => handleLinkClient(null)}
                  className="rounded bg-slate-100 px-2 py-1 text-xs text-slate-600"
                >
                  Délier
                </button>
              )}
            </div>
            {clientSearch.length >= 2 && clientResults.length > 0 && (
              <ul className="max-h-24 overflow-y-auto rounded border border-slate-200 text-xs">
                {clientResults.map((c) => (
                  <li key={c.id}>
                    <button
                      onClick={() => handleLinkClient(c.id)}
                      className="block w-full px-2 py-1 text-left hover:bg-slate-50"
                    >
                      {c.nom} {c.vip && '⭐'}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {selected.kind === 'reservation' && (
            <div className="space-y-2 text-sm">
              <p className="text-slate-500">
                {selected.data.date_arrivee} → {selected.data.date_depart} · {selected.data.statut}
              </p>
              {(selected.data.statut === 'EN_ATTENTE' || selected.data.statut === 'CONFIRMEE') && (
                <button
                  onClick={handleCancel}
                  disabled={cancelReservation.isPending}
                  className="rounded bg-red-600 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
                >
                  Annuler la réservation
                </button>
              )}
              <label className="block text-xs text-slate-500">Note</label>
              <textarea
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-xs"
                rows={2}
                value={noteDraft}
                onChange={(e) => setNoteDraft(e.target.value)}
              />
              <button
                onClick={handleSaveNotes}
                disabled={updateReservationNotes.isPending}
                className="rounded bg-slate-700 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
              >
                Enregistrer la note
              </button>
            </div>
          )}

          {selected.kind === 'sejour' && (
            <div className="space-y-2 text-sm">
              <p className="text-slate-500">
                Arrivé le {selected.data.date_arrivee_reelle.slice(0, 10)} · départ prévu{' '}
                {selected.data.date_depart_prevue}
              </p>
              {selected.data.statut === 'EN_COURS' && (
                <div className="flex items-center gap-2">
                  <label className="text-xs text-slate-500">Nouvelle date de départ</label>
                  <input
                    type="date"
                    className="rounded border border-slate-300 px-2 py-1 text-xs"
                    value={newDepartDate}
                    onChange={(e) => setNewDepartDate(e.target.value)}
                  />
                  <button
                    onClick={handleSaveDepartDate}
                    disabled={rescheduleSejourDates.isPending || !newDepartDate}
                    className="rounded bg-slate-700 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
                  >
                    Enregistrer
                  </button>
                </div>
              )}
              <label className="block text-xs text-slate-500">Note</label>
              <textarea
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-xs"
                rows={2}
                value={noteDraft}
                onChange={(e) => setNoteDraft(e.target.value)}
              />
              <button
                onClick={handleSaveNotes}
                disabled={updateSejourNotes.isPending}
                className="rounded bg-slate-700 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
              >
                Enregistrer la note
              </button>
            </div>
          )}
        </div>
      )}

      <p className="mt-3 text-xs text-slate-400">
        Le check-in d'une réservation se fait depuis le tableau des chambres.
      </p>
    </div>
  )
}

function RoomRowDroppableSimple({
  id,
  width,
  children,
}: {
  id: string
  width: number
  children: React.ReactNode
}) {
  const { setNodeRef, isOver } = useDroppable({ id })
  return (
    <div
      ref={setNodeRef}
      className={`relative flex-1 ${isOver ? 'bg-indigo-50' : ''}`}
      style={{ height: 40, minWidth: width }}
    >
      {children}
    </div>
  )
}
