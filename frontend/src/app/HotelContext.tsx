import { useQuery } from '@tanstack/react-query'
import { createContext, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { apiGetList } from '../api/client'
import type { Hotel } from '../api/types'
import { useAuth } from './AuthContext'

interface HotelContextValue {
  hotels: Hotel[]
  currentHotelId: number | null
  setCurrentHotelId: (id: number) => void
  /** false pour un compte lié à un seul hôtel : pas de sélecteur à afficher. */
  canSwitchHotel: boolean
}

const HotelContext = createContext<HotelContextValue | null>(null)

export function HotelProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  const { data: hotels = [] } = useQuery({
    queryKey: ['hotels'],
    queryFn: () => apiGetList<Hotel>('/core/hotels/'),
    enabled: !!user,
  })
  const [currentHotelId, setCurrentHotelId] = useState<number | null>(null)

  useEffect(() => {
    if (user?.hotel) {
      setCurrentHotelId(user.hotel.id)
    } else if (hotels.length > 0 && currentHotelId === null) {
      setCurrentHotelId(hotels[0].id)
    }
  }, [user, hotels, currentHotelId])

  return (
    <HotelContext.Provider
      value={{ hotels, currentHotelId, setCurrentHotelId, canSwitchHotel: !user?.hotel }}
    >
      {children}
    </HotelContext.Provider>
  )
}

export function useHotel() {
  const ctx = useContext(HotelContext)
  if (!ctx) throw new Error('useHotel doit être utilisé dans un HotelProvider')
  return ctx
}
