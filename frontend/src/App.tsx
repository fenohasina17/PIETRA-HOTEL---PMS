import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './app/AppLayout'
import { AuthProvider } from './app/AuthContext'
import { HotelProvider } from './app/HotelContext'
import { ProtectedRoute } from './app/ProtectedRoute'
import { ActivitesPage } from './features/activites/ActivitesPage'
import { LoginPage } from './features/auth/LoginPage'
import { BoutiquePage } from './features/boutique/BoutiquePage'
import { CaissePage } from './features/caisse/CaissePage'
import { ClientsPage } from './features/clients/ClientsPage'
import { DashboardPage } from './features/dashboard/DashboardPage'
import { HousekeepingList } from './features/housekeeping/HousekeepingList'
import { MaintenanceList } from './features/maintenance/MaintenanceList'
import { ReservationsPage } from './features/reservations/ReservationsPage'
import { VenteComptantPage } from './features/reservations/VenteComptantPage'
import { RestaurantPage } from './features/restaurant/RestaurantPage'
import { RoomBoard } from './features/rooms/RoomBoard'
import { TarificationPage } from './features/tarification/TarificationPage'

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <HotelProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route element={<ProtectedRoute />}>
              <Route element={<AppLayout />}>
                <Route index element={<Navigate to="/rooms" replace />} />
                <Route path="/rooms" element={<RoomBoard />} />
                <Route path="/reservations" element={<ReservationsPage />} />
                <Route path="/clients" element={<ClientsPage />} />
                <Route path="/caisse" element={<CaissePage />} />
                <Route path="/boutique" element={<BoutiquePage />} />
                <Route path="/activites" element={<ActivitesPage />} />
                <Route path="/vente-comptant" element={<VenteComptantPage />} />
                <Route path="/restaurant" element={<RestaurantPage />} />
                <Route path="/tarification" element={<TarificationPage />} />
                <Route path="/tableau-de-bord" element={<DashboardPage />} />
                <Route path="/housekeeping" element={<HousekeepingList />} />
                <Route path="/maintenance" element={<MaintenanceList />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/rooms" replace />} />
          </Routes>
        </HotelProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
