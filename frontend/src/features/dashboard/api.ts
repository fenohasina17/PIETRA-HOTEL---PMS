import { useQuery } from '@tanstack/react-query'
import { apiGet } from '../../api/client'
import type { ArriveesDeparts, CaParType, DirectionRow, OccupationJour } from '../../api/types'

interface PeriodeParams {
  dateDebut?: string
  dateFin?: string
}

function periodeQuery({ dateDebut, dateFin }: PeriodeParams) {
  const params = new URLSearchParams()
  if (dateDebut) params.set('date_debut', dateDebut)
  if (dateFin) params.set('date_fin', dateFin)
  return params.toString()
}

export function useOccupation(hotelId: number | null, periode: PeriodeParams) {
  return useQuery({
    queryKey: ['report-occupation', hotelId, periode.dateDebut, periode.dateFin],
    queryFn: () =>
      apiGet<OccupationJour[]>(`/reports/occupation/?hotel=${hotelId}&${periodeQuery(periode)}`),
    enabled: hotelId !== null,
  })
}

export function useChiffreAffaires(hotelId: number | null, periode: PeriodeParams) {
  return useQuery({
    queryKey: ['report-ca', hotelId, periode.dateDebut, periode.dateFin],
    queryFn: () =>
      apiGet<CaParType>(`/reports/chiffre-affaires/?hotel=${hotelId}&${periodeQuery(periode)}`),
    enabled: hotelId !== null,
  })
}

export function useArriveesDeparts(hotelId: number | null, date?: string) {
  return useQuery({
    queryKey: ['report-arrivees-departs', hotelId, date],
    queryFn: () =>
      apiGet<ArriveesDeparts>(
        `/reports/arrivees-departs/?hotel=${hotelId}${date ? `&date=${date}` : ''}`,
      ),
    enabled: hotelId !== null,
  })
}

export function useDirection(periode: PeriodeParams, enabled: boolean) {
  return useQuery({
    queryKey: ['report-direction', periode.dateDebut, periode.dateFin],
    queryFn: () => apiGet<DirectionRow[]>(`/reports/direction/?${periodeQuery(periode)}`),
    enabled,
  })
}
