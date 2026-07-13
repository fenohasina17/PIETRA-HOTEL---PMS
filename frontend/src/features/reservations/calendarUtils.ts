import type { Reservation, Room, Sejour } from '../../api/types'

export function addDays(iso: string, days: number): string {
  const date = new Date(`${iso}T00:00:00`)
  date.setDate(date.getDate() + days)
  return date.toISOString().slice(0, 10)
}

export function buildDateColumns(windowStart: string, count: number): string[] {
  return Array.from({ length: count }, (_, i) => addDays(windowStart, i))
}

export function daysBetween(a: string, b: string): number {
  const msPerDay = 24 * 60 * 60 * 1000
  return Math.round(
    (new Date(`${b}T00:00:00`).getTime() - new Date(`${a}T00:00:00`).getTime()) / msPerDay,
  )
}

export interface BarPosition {
  colStart: number
  colSpan: number
}

// Une barre qui déborde de la fenêtre visible est tronquée au bord (pas cachée entièrement),
// pour garder un peu de contexte sur ce qui continue avant/après.
export function computeBarPosition(
  windowStart: string,
  columnsCount: number,
  dateArrivee: string,
  dateDepart: string,
): BarPosition | null {
  const startOffset = daysBetween(windowStart, dateArrivee)
  const endOffset = daysBetween(windowStart, dateDepart)
  const colStart = Math.max(startOffset, 0)
  const colEnd = Math.min(endOffset, columnsCount)
  if (colEnd <= colStart) return null
  return { colStart, colSpan: colEnd - colStart }
}

function overlaps(aStart: string, aEnd: string, bStart: string, bEnd: string): boolean {
  return aStart < bEnd && aEnd > bStart
}

// Pré-vérification côté client, sur les données déjà en cache pour la fenêtre visible —
// un accélérateur d'UX (retour instantané sans aller-retour réseau), jamais la source de
// vérité : le serveur revalide toujours tout (chevauchement, hôtel, type de chambre...).
export function hasOverlapConflict(
  roomId: number,
  dateArrivee: string,
  dateDepart: string,
  excludeIds: { reservationId?: number; sejourId?: number },
  reservations: Reservation[],
  sejours: Sejour[],
): boolean {
  const reservationConflict = reservations.some((r) => {
    if (r.id === excludeIds.reservationId) return false
    if (r.room !== roomId) return false
    if (r.statut !== 'EN_ATTENTE' && r.statut !== 'CONFIRMEE') return false
    return overlaps(dateArrivee, dateDepart, r.date_arrivee, r.date_depart)
  })
  if (reservationConflict) return true

  return sejours.some((s) => {
    if (s.id === excludeIds.sejourId) return false
    if (s.room !== roomId) return false
    if (s.statut !== 'EN_COURS') return false
    return overlaps(dateArrivee, dateDepart, s.date_arrivee_reelle.slice(0, 10), s.date_depart_prevue)
  })
}

export function isRoomAttribuable(room: Room): boolean {
  return room.est_attribuable
}
