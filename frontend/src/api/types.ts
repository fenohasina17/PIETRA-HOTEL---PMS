export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export type HotelCode = 'ANALAKELY' | 'AMBALAKOSOA' | 'MAJUNGA'
export type Role =
  | 'ADMIN'
  | 'DIRECTION'
  | 'RECEPTION'
  | 'GOUVERNANTE'
  | 'FEMME_DE_CHAMBRE'
  | 'TECHNICIEN'

export interface Hotel {
  id: number
  code: HotelCode
  nom: string
  ville: string
  categorie_etoiles: number | null
  adresse: string
  devise_defaut: string
  fuseau_horaire: string
}

export interface HotelFeature {
  id: number
  hotel: number
  module: string
  actif: boolean
}

export interface CurrentUser {
  id: number
  username: string
  first_name: string
  last_name: string
  role: Role
  hotel: Hotel | null
}

export interface RoomType {
  id: number
  hotel: number
  code: string
  nom: string
  capacite_adulte: number
  capacite_enfant: number
  description: string
}

export type Occupation = 'VACANT' | 'OCCUPE' | 'ARRIVEE_PREVUE' | 'DEPART_PREVU'
export type Proprete = 'PROPRE' | 'SALE' | 'EN_COURS' | 'INSPECTEE'
export type Disponibilite = 'EN_SERVICE' | 'OOS' | 'OOO'

export interface Room {
  id: number
  hotel: number
  room_type: number
  room_type_nom: string
  numero: string
  etage: string
  occupation: Occupation
  proprete: Proprete
  disponibilite: Disponibilite
  derniere_inspection_at: string | null
  notes: string
  est_vendable: boolean
  est_attribuable: boolean
}

export type HousekeepingTaskType = 'BLANC' | 'RECOUCHE' | 'REFRESH'
export type HousekeepingTaskStatut = 'A_FAIRE' | 'EN_COURS' | 'TERMINEE' | 'CONTROLEE'

export interface HousekeepingTask {
  id: number
  room: number
  date: string
  type: HousekeepingTaskType
  assignee: number | null
  statut: HousekeepingTaskStatut
  debut_at: string | null
  fin_at: string | null
  duree_estimee_min: number
  notes: string
}

export type TicketCategorie =
  | 'PLOMBERIE'
  | 'ELEC'
  | 'CLIM'
  | 'MOBILIER'
  | 'INFORMATIQUE'
  | 'AUTRE'
export type TicketPriorite = 'BASSE' | 'NORMALE' | 'HAUTE' | 'URGENTE'
export type TicketStatut = 'OUVERT' | 'ASSIGNE' | 'EN_COURS' | 'RESOLU' | 'CLOS'

export interface MaintenanceTicket {
  id: number
  hotel: number
  room: number | null
  zone: string
  categorie: TicketCategorie
  priorite: TicketPriorite
  statut: TicketStatut
  declare_par: number | null
  assigne_a: number | null
  bloque_vente: boolean
  description: string
  cree_at: string
  resolu_at: string | null
}
