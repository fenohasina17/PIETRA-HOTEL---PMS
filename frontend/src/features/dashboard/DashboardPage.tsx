import { BedDouble, DoorOpen, LogIn, Star, Wallet } from 'lucide-react'
import { useState } from 'react'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import { StatCard } from '../../components/StatCard'
import { useHotel } from '../../app/HotelContext'
import { useArriveesDeparts, useChiffreAffaires, useDirection, useOccupation } from './api'

function isoDaysAgo(days: number) {
  const date = new Date()
  date.setDate(date.getDate() - days)
  return date.toISOString().slice(0, 10)
}

export function DashboardPage() {
  const { currentHotelId, canSwitchHotel } = useHotel()
  const [dateDebut, setDateDebut] = useState(isoDaysAgo(6))
  const [dateFin, setDateFin] = useState(isoDaysAgo(0))

  const { data: occupation = [] } = useOccupation(currentHotelId, { dateDebut, dateFin })
  const { data: ca = {} } = useChiffreAffaires(currentHotelId, { dateDebut, dateFin })
  const { data: arriveesDeparts } = useArriveesDeparts(currentHotelId)
  const { data: direction = [] } = useDirection({ dateDebut, dateFin }, canSwitchHotel)

  const tauxMoyen =
    occupation.length > 0
      ? occupation.reduce((sum, jour) => sum + jour.taux, 0) / occupation.length
      : 0
  const caTotal = Object.values(ca).reduce((sum, montant) => sum + Number(montant), 0)

  return (
    <div className="space-y-6">
      <PageHeader
        title="Tableau de bord"
        subtitle="Vue d'ensemble de l'activité sur la période sélectionnée"
        actions={
          <div className="flex items-center gap-2 text-sm">
            <label className="text-slate-500">Du</label>
            <input
              type="date"
              className="rounded-lg border border-slate-300 px-2 py-1.5"
              value={dateDebut}
              onChange={(e) => setDateDebut(e.target.value)}
            />
            <label className="text-slate-500">au</label>
            <input
              type="date"
              className="rounded-lg border border-slate-300 px-2 py-1.5"
              value={dateFin}
              onChange={(e) => setDateFin(e.target.value)}
            />
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard
          label="Taux d'occupation moyen"
          value={`${(tauxMoyen * 100).toFixed(0)}%`}
          icon={BedDouble}
          accent="indigo"
        />
        <StatCard
          label="Chiffre d'affaires (période)"
          value={caTotal.toLocaleString('fr-FR')}
          icon={Wallet}
          accent="emerald"
        />
        <StatCard
          label="Arrivées du jour"
          value={String(arriveesDeparts?.arrivees.length ?? 0)}
          icon={LogIn}
          accent="amber"
        />
        <StatCard
          label="Départs du jour"
          value={String(arriveesDeparts?.departs.length ?? 0)}
          icon={DoorOpen}
          accent="purple"
        />
        <StatCard
          label="Clients VIP en séjour"
          value={String(arriveesDeparts?.vip_en_cours ?? 0)}
          icon={Star}
          accent="rose"
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card title="Occupation">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Date</th>
                <th className="px-3 py-2">Occupées</th>
                <th className="px-3 py-2">Taux</th>
              </tr>
            </thead>
            <tbody>
              {occupation.map((jour) => (
                <tr key={jour.date} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-2">{jour.date}</td>
                  <td className="px-3 py-2">
                    {jour.chambres_occupees} / {jour.chambres_total}
                  </td>
                  <td className="px-3 py-2">{(jour.taux * 100).toFixed(0)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>

        <Card title="Chiffre d'affaires par type">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Montant</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(ca).map(([type, montant]) => (
                <tr key={type} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-2">{type}</td>
                  <td className="px-3 py-2">{montant}</td>
                </tr>
              ))}
              {Object.keys(ca).length === 0 && (
                <tr>
                  <td colSpan={2} className="px-3 py-4 text-center text-slate-400">
                    Aucune ligne sur la période.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card title="Arrivées du jour">
          <ul className="space-y-1 text-sm">
            {arriveesDeparts?.arrivees.map((r) => (
              <li key={r.id} className="border-b border-slate-100 py-1.5">
                {r.client_nom} <span className="text-xs text-slate-400">({r.nb_nuits} nuit(s))</span>
              </li>
            ))}
            {arriveesDeparts && arriveesDeparts.arrivees.length === 0 && (
              <li className="text-slate-400">Aucune arrivée prévue.</li>
            )}
          </ul>
        </Card>

        <Card title="Départs du jour">
          <ul className="space-y-1 text-sm">
            {arriveesDeparts?.departs.map((s) => (
              <li key={s.id} className="border-b border-slate-100 py-1.5">
                {s.client_nom}
              </li>
            ))}
            {arriveesDeparts && arriveesDeparts.departs.length === 0 && (
              <li className="text-slate-400">Aucun départ prévu.</li>
            )}
          </ul>
        </Card>
      </div>

      {canSwitchHotel && (
        <Card title="Comparaison entre hôtels">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
                <th className="px-3 py-2">Hôtel</th>
                <th className="px-3 py-2">Taux d'occupation moyen</th>
                <th className="px-3 py-2">CA total</th>
              </tr>
            </thead>
            <tbody>
              {direction.map((row) => (
                <tr key={row.hotel} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-2">{row.hotel_nom}</td>
                  <td className="px-3 py-2">{(row.taux_occupation_moyen * 100).toFixed(0)}%</td>
                  <td className="px-3 py-2">{row.ca_total}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  )
}
