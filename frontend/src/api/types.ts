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
  prix_nuit: string
}

export interface TarifSaisonnier {
  id: number
  saison: number
  room_type: number
  room_type_nom: string
  prix_nuit: string
}

export interface Saison {
  id: number
  hotel: number
  nom: string
  date_debut: string
  date_fin: string
  tarifs: TarifSaisonnier[]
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

export type ReservationStatut = 'EN_ATTENTE' | 'CONFIRMEE' | 'ARRIVEE' | 'ANNULEE' | 'NO_SHOW'
export type ReservationSource = 'DIRECT' | 'TELEPHONE' | 'EN_LIGNE' | 'AGENCE'

export interface Reservation {
  id: number
  hotel: number
  room_type: number
  room: number | null
  date_arrivee: string
  date_depart: string
  nb_adultes: number
  nb_enfants: number
  statut: ReservationStatut
  client_nom: string
  client_telephone: string
  client_email: string
  client: number | null
  client_vip: boolean | null
  source: ReservationSource
  prix_nuit_applique: string
  notes: string
  nb_nuits: number
  created_at: string
}

export type SejourStatut = 'EN_COURS' | 'TERMINE'

export interface Sejour {
  id: number
  hotel: number
  reservation: number | null
  room: number
  date_arrivee_reelle: string
  date_depart_prevue: string
  date_depart_reelle: string | null
  nb_adultes: number
  nb_enfants: number
  client_nom: string
  client: number | null
  client_vip: boolean | null
  statut: SejourStatut
  notes: string
}

export type LigneFolioType =
  | 'HEBERGEMENT'
  | 'BOUTIQUE'
  | 'ACTIVITE'
  | 'RESTAURANT'
  | 'DIVERS'
export type ModePaiement = 'ESPECES' | 'CARTE' | 'MOBILE_MONEY' | 'VIREMENT' | 'AUTRE'

export interface LigneFolio {
  id: number
  folio: number
  type: LigneFolioType
  libelle: string
  quantite: number
  montant_unitaire: string
  date: string
  cree_par: number | null
  montant_total: string
}

export interface Paiement {
  id: number
  folio: number
  montant: string
  mode_paiement: ModePaiement
  cree_par: number | null
  date: string
  notes: string
}

export interface Folio {
  id: number
  sejour: number | null
  client_nom: string
  client: number | null
  hotel: number
  statut: 'OUVERT' | 'CLOTURE'
  ouvert_at: string
  cloture_at: string | null
  lignes: LigneFolio[]
  paiements: Paiement[]
  total_lignes: string
  total_paiements: string
  solde: string
}

export type SessionCaisseStatut = 'OUVERTE' | 'CLOTUREE'

export interface SessionCaisse {
  id: number
  hotel: number
  caissier: number
  statut: SessionCaisseStatut
  fond_ouverture: string
  ouverte_at: string
  fond_cloture_declare: string | null
  cloturee_at: string | null
  notes: string
  total_par_mode: Record<string, string>
  total_encaisse: string
  ecart: string | null
}

export type ArticleCategorie = 'BOUTIQUE' | 'PIECE_MAINTENANCE' | 'AUTRE'

export interface Article {
  id: number
  hotel: number
  code: string
  nom: string
  categorie: ArticleCategorie
  prix_vente: string
  unite: string
  seuil_alerte: number | null
  stock_actuel: string
}

export type MouvementStockType = 'ENTREE' | 'VENTE' | 'AJUSTEMENT'

export interface MouvementStock {
  id: number
  article: number
  type: MouvementStockType
  quantite: string
  date: string
  cree_par: number | null
  notes: string
  ligne_folio: number | null
}

export type ActiviteType = 'PISCINE' | 'SALLE_SPORT' | 'SPA' | 'HAMMAM' | 'MASSAGE'

export interface Ressource {
  id: number
  hotel: number
  nom: string
  type: ActiviteType
  capacite: number
}

export interface Prestation {
  id: number
  hotel: number
  type: ActiviteType
  nom: string
  prix: string
  duree_minutes: number | null
  necessite_creneau: boolean
}

export type CreneauStatut = 'CONFIRME' | 'ANNULE'

export interface CreneauReservation {
  id: number
  hotel: number
  prestation: number
  ressource: number
  folio: number
  debut: string
  fin: string
  statut: CreneauStatut
  ligne_folio: number | null
  notes: string
}

export type PlatCategorie = 'ENTREE' | 'PLAT' | 'DESSERT' | 'BOISSON' | 'AUTRE'

export interface Plat {
  id: number
  hotel: number
  categorie: PlatCategorie
  nom: string
  prix: string
}

export interface LigneCommande {
  id: number
  commande: number
  plat: number
  quantite: number
  prix_unitaire: string
  notes: string
  montant_total: string
}

export type CommandeStatut = 'OUVERTE' | 'CLOTUREE'

export interface Commande {
  id: number
  hotel: number
  folio: number
  table: string
  statut: CommandeStatut
  ouverte_at: string
  cloturee_at: string | null
  notes: string
  lignes: LigneCommande[]
  total: string
}

export interface OccupationJour {
  date: string
  chambres_occupees: number
  chambres_total: number
  taux: number
}

export type CaParType = Partial<Record<LigneFolioType, string>>

export interface ArriveesDeparts {
  arrivees: Reservation[]
  departs: Sejour[]
  vip_en_cours: number
}

export interface DirectionRow {
  hotel: number
  hotel_nom: string
  taux_occupation_moyen: number
  ca_total: string
  ca_par_type: CaParType
}

export interface Client {
  id: number
  hotel: number
  nom: string
  telephone: string
  email: string
  preferences: string
  vip: boolean
  notes: string
  cree_at: string
}

export interface ClientHistorique {
  reservations: Reservation[]
  sejours: Sejour[]
}

export type AssistanceRequestStatut = 'A_FAIRE' | 'EN_COURS' | 'TERMINEE'

export interface AssistanceRequest {
  id: number
  hotel: number
  sejour: number
  description: string
  statut: AssistanceRequestStatut
  cree_par: number | null
  cree_at: string
  debut_at: string | null
  fin_at: string | null
}
