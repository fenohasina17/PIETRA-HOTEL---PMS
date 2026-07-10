import { useState } from 'react'
import { ApiError } from '../../api/client'
import { useCheckOutSejour, useFolioBySejour, useSejourByRoom } from './api'
import { FolioBody } from './FolioBody'

export function FolioPanel({ roomId }: { roomId: number }) {
  const { data: sejour } = useSejourByRoom(roomId)
  const { data: folio } = useFolioBySejour(sejour?.id ?? null)
  const checkOut = useCheckOutSejour()
  const [error, setError] = useState<string | null>(null)

  if (!sejour || !folio) return null

  const handleCheckOut = async () => {
    setError(null)
    try {
      await checkOut.mutateAsync(sejour.id)
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  return (
    <FolioBody
      folio={folio}
      title={`Folio · ${sejour.client_nom}`}
      footer={
        <>
          {error && <p className="mb-2 text-sm text-red-600">{error}</p>}
          <button
            onClick={() => void handleCheckOut()}
            disabled={checkOut.isPending}
            className="w-full rounded bg-slate-800 px-3 py-2 text-sm font-medium text-white hover:bg-slate-900 disabled:opacity-50"
          >
            Check-out
          </button>
        </>
      }
    />
  )
}
