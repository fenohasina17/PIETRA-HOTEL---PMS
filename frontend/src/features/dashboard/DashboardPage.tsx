import { useState } from 'react'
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

  return (
    <div className="space-y-6">
      <div className="flex items-end gap-4">
        <h2 className="text-lg font-semibold text-slate-800">Tableau de bord</h2>
        <div className="flex items-center gap-2 text-sm">
          <label className="text-slate-500">Du</label>
          <input
            type="date"
            className="rounded border border-slate-300 px-2 py-1"
            value={dateDebut}
            onChange={(e) => setDateDebut(e.target.value)}
          />
          <label className="text-slate-500">au</label>
          <input
            type="date"
            className="rounded border border-slate-300 px-2 py-1"
            value={dateFin}
            onChange={(e) => setDateFin(e.target.value)}
          />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h3 className="mb-1 text-sm font-semibold text-slate-800">Occupation</h3>
          <p className="mb-3 text-xs text-slate-400">
            Taux moyen sur la période : {(tauxMoyen * 100).toFixed(0)}%
          </p>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-slate-500">
                <th className="py-1">Date</th>
                <th className="py-1">Occupées</th>
                <th className="py-1">Taux</th>
              </tr>
            </thead>
            <tbody>
              {occupation.map((jour) => (
                <tr key={jour.date} className="border-b border-slate-100">
                  <td className="py-1">{jour.date}</td>
                  <td className="py-1">
                    {jour.chambres_occupees} / {jour.chambres_total}
                  </td>
                  <td className="py-1">{(jour.taux * 100).toFixed(0)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-800">Chiffre d'affaires par type</h3>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-slate-500">
                <th className="py-1">Type</th>
                <th className="py-1">Montant</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(ca).map(([type, montant]) => (
                <tr key={type} className="border-b border-slate-100">
                  <td className="py-1">{type}</td>
                  <td className="py-1">{montant}</td>
                </tr>
              ))}
              {Object.keys(ca).length === 0 && (
                <tr>
                  <td colSpan={2} className="py-2 text-center text-slate-400">
                    Aucune ligne sur la période.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-800">Arrivées du jour</h3>
          <ul className="space-y-1 text-sm">
            {arriveesDeparts?.arrivees.map((r) => (
              <li key={r.id} className="border-b border-slate-100 py-1">
                {r.client_nom} <span className="text-xs text-slate-400">({r.nb_nuits} nuit(s))</span>
              </li>
            ))}
            {arriveesDeparts && arriveesDeparts.arrivees.length === 0 && (
              <li className="text-slate-400">Aucune arrivée prévue.</li>
            )}
          </ul>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-800">Départs du jour</h3>
          <ul className="space-y-1 text-sm">
            {arriveesDeparts?.departs.map((s) => (
              <li key={s.id} className="border-b border-slate-100 py-1">
                {s.client_nom}
              </li>
            ))}
            {arriveesDeparts && arriveesDeparts.departs.length === 0 && (
              <li className="text-slate-400">Aucun départ prévu.</li>
            )}
          </ul>
        </div>
      </div>

      {canSwitchHotel && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-800">Comparaison entre hôtels</h3>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-left text-slate-500">
                <th className="py-1">Hôtel</th>
                <th className="py-1">Taux d'occupation moyen</th>
                <th className="py-1">CA total</th>
              </tr>
            </thead>
            <tbody>
              {direction.map((row) => (
                <tr key={row.hotel} className="border-b border-slate-100">
                  <td className="py-1">{row.hotel_nom}</td>
                  <td className="py-1">{(row.taux_occupation_moyen * 100).toFixed(0)}%</td>
                  <td className="py-1">{row.ca_total}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
