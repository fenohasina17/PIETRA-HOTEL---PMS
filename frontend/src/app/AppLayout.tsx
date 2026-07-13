import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from './AuthContext'
import { useHotel } from './HotelContext'

const NAV_ITEMS = [
  { to: '/tableau-de-bord', label: 'Tableau de bord' },
  { to: '/rooms', label: 'Chambres' },
  { to: '/reservations', label: 'Réservations' },
  { to: '/caisse', label: 'Caisse' },
  { to: '/boutique', label: 'Boutique' },
  { to: '/activites', label: 'Activités' },
  { to: '/vente-comptant', label: 'Vente comptant' },
  { to: '/restaurant', label: 'Restaurant' },
  { to: '/tarification', label: 'Tarification' },
  { to: '/housekeeping', label: 'Ménage' },
  { to: '/maintenance', label: 'Maintenance' },
]

export function AppLayout() {
  const { user, logout } = useAuth()
  const { hotels, currentHotelId, setCurrentHotelId, canSwitchHotel } = useHotel()

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-3">
        <div className="flex items-center gap-6">
          <span className="font-semibold text-slate-800">PIETRA HOTEL</span>
          <nav className="flex gap-4">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `text-sm font-medium ${isActive ? 'text-indigo-600' : 'text-slate-500 hover:text-slate-800'}`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </div>
        <div className="flex items-center gap-4">
          {canSwitchHotel ? (
            <select
              className="rounded border border-slate-300 px-2 py-1 text-sm"
              value={currentHotelId ?? ''}
              onChange={(e) => setCurrentHotelId(Number(e.target.value))}
            >
              {hotels.map((hotel) => (
                <option key={hotel.id} value={hotel.id}>
                  {hotel.nom}
                </option>
              ))}
            </select>
          ) : (
            <span className="text-sm text-slate-500">{user?.hotel?.nom}</span>
          )}
          <span className="text-sm text-slate-700">{user?.first_name || user?.username}</span>
          <button
            onClick={() => void logout()}
            className="rounded bg-slate-100 px-3 py-1 text-sm text-slate-600 hover:bg-slate-200"
          >
            Déconnexion
          </button>
        </div>
      </header>
      <main className="p-6">
        <Outlet />
      </main>
    </div>
  )
}
