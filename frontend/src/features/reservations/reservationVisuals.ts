import type { ReservationStatut, SejourStatut } from '../../api/types'

export const RESERVATION_STATUT_COLOR: Record<ReservationStatut, string> = {
  EN_ATTENTE: 'bg-amber-100 border-amber-400 text-amber-900',
  CONFIRMEE: 'bg-indigo-100 border-indigo-400 text-indigo-900',
  ARRIVEE: 'bg-slate-100 border-slate-300 text-slate-500',
  ANNULEE: 'bg-slate-100 border-slate-300 text-slate-400 line-through',
  NO_SHOW: 'bg-red-100 border-red-300 text-red-500',
}

export const SEJOUR_STATUT_COLOR: Record<SejourStatut, string> = {
  EN_COURS: 'bg-emerald-100 border-emerald-500 text-emerald-900',
  TERMINE: 'bg-slate-100 border-slate-300 text-slate-400',
}
