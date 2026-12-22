import {
  BedDouble,
  CalendarDays,
  Dumbbell,
  LayoutDashboard,
  LogOut,
  Receipt,
  Settings2,
  ShoppingBag,
  Sparkles,
  Users,
  Utensils,
  Wallet,
  Wrench,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { NavLink, Outlet } from 'react-router-dom'
import type { Role } from '../api/types'
import { useAuth } from './AuthContext'
import { useHotel } from './HotelContext'

// Pages dont l'API est verrouillée même en lecture (caisse/folios/rapports, Lot 12) : masquées
// pour les rôles qui de toute façon recevraient un 403 sur le fetch de liste, pas juste un
// bouton désactivé — sans ça la page serait accessible mais vide/cassée.
const FINANCIAL_ROLES: Role[] = ['RECEPTION', 'ADMIN', 'DIRECTION']

const NAV_ITEMS: { to: string; label: string; icon: LucideIcon; roles?: Role[] }[] = [
  { to: '/tableau-de-bord', label: 'Tableau de bord', icon: LayoutDashboard, roles: FINANCIAL_ROLES },
  { to: '/rooms', label: 'Chambres', icon: BedDouble },
  { to: '/reservations', label: 'Réservations', icon: CalendarDays },
  { to: '/clients', label: 'Clients', icon: Users },
  { to: '/caisse', label: 'Caisse', icon: Wallet, roles: FINANCIAL_ROLES },
  { to: '/boutique', label: 'Boutique', icon: ShoppingBag },
  { to: '/activites', label: 'Activités', icon: Dumbbell },
  { to: '/vente-comptant', label: 'Vente comptant', icon: Receipt, roles: FINANCIAL_ROLES },
  { to: '/restaurant', label: 'Restaurant', icon: Utensils },
  { to: '/tarification', label: 'Tarification', icon: Settings2 },
  { to: '/housekeeping', label: 'Ménage', icon: Sparkles },
  { to: '/maintenance', label: 'Maintenance', icon: Wrench },
]

export function AppLayout() {
  const { user, logout } = useAuth()
  const { hotels, currentHotelId, setCurrentHotelId, canSwitchHotel } = useHotel()
  const visibleNavItems = NAV_ITEMS.filter((item) => !item.roles || (user && item.roles.includes(user.role)))

  return (
    <div className="flex min-h-screen bg-slate-50">
      <aside className="flex w-60 shrink-0 flex-col border-r border-slate-200 bg-white">
        <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-4">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white">
            P
          </div>
          <span className="font-semibold text-slate-800">Pietra Hotel</span>
        </div>

        <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-4">
          {visibleNavItems.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-indigo-50 text-indigo-700'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                  }`
                }
              >
                <Icon size={18} strokeWidth={2} />
                {item.label}
              </NavLink>
            )
          })}
        </nav>
      </aside>

      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-3">
          {canSwitchHotel ? (
            <select
              className="rounded-lg border border-slate-300 px-2 py-1.5 text-sm"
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
            <span className="text-sm font-medium text-slate-700">{user?.hotel?.nom}</span>
          )}

          <div className="flex items-center gap-4">
            <span className="text-sm text-slate-600">{user?.first_name || user?.username}</span>
            <button
              onClick={() => void logout()}
              className="flex items-center gap-1.5 rounded-lg bg-slate-100 px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-200"
            >
              <LogOut size={15} />
              Déconnexion
            </button>
          </div>
        </header>
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
