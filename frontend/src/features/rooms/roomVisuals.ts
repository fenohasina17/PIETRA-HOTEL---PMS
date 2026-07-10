import type { Disponibilite, Occupation, Proprete } from '../../api/types'

// Fond de case = propreté (le principal repère visuel de la gouvernante).
export const PROPRETE_BG: Record<Proprete, string> = {
  PROPRE: 'bg-green-50',
  INSPECTEE: 'bg-emerald-100',
  EN_COURS: 'bg-yellow-50',
  SALE: 'bg-red-50',
}

export const PROPRETE_LABEL: Record<Proprete, string> = {
  PROPRE: 'Propre',
  INSPECTEE: 'Inspectée',
  EN_COURS: 'Ménage en cours',
  SALE: 'Sale',
}

// Bordure = occupation (repère de la réception).
export const OCCUPATION_BORDER: Record<Occupation, string> = {
  VACANT: 'border-slate-300',
  OCCUPE: 'border-indigo-500',
  ARRIVEE_PREVUE: 'border-amber-400',
  DEPART_PREVU: 'border-purple-400',
}

export const OCCUPATION_LABEL: Record<Occupation, string> = {
  VACANT: 'Vacante',
  OCCUPE: 'Occupée',
  ARRIVEE_PREVUE: 'Arrivée prévue',
  DEPART_PREVU: 'Départ prévu',
}

export const DISPONIBILITE_LABEL: Record<Disponibilite, string> = {
  EN_SERVICE: 'En service',
  OOS: 'Hors service (temporaire)',
  OOO: 'Hors service (travaux)',
}
