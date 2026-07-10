import { useState } from 'react'
import { ApiError } from '../../api/client'
import { useHotel } from '../../app/HotelContext'
import { usePrestations, useRessources, useReserverCreneau, useVendrePrestation } from '../activites/api'
import { useArticles, useSellArticle } from '../boutique/api'
import { useAddFolioLine, useAddPayment, useCheckOutSejour, useFolioBySejour, useSejourByRoom } from './api'

const MODES_PAIEMENT = ['ESPECES', 'CARTE', 'MOBILE_MONEY', 'VIREMENT', 'AUTRE']

function defaultDebut() {
  const dans1h = new Date(Date.now() + 60 * 60 * 1000)
  dans1h.setSeconds(0, 0)
  return dans1h.toISOString().slice(0, 16)
}

export function FolioPanel({ roomId }: { roomId: number }) {
  const { currentHotelId } = useHotel()
  const { data: sejour } = useSejourByRoom(roomId)
  const { data: folio } = useFolioBySejour(sejour?.id ?? null)
  const { data: articles = [] } = useArticles(currentHotelId, 'BOUTIQUE')
  const { data: prestations = [] } = usePrestations(currentHotelId)
  const { data: ressources = [] } = useRessources(currentHotelId)
  const addLine = useAddFolioLine()
  const addPayment = useAddPayment()
  const sellArticle = useSellArticle()
  const vendrePrestation = useVendrePrestation()
  const reserverCreneau = useReserverCreneau()
  const checkOut = useCheckOutSejour()
  const [error, setError] = useState<string | null>(null)

  const [libelle, setLibelle] = useState('')
  const [montantLigne, setMontantLigne] = useState('')
  const [montantPaiement, setMontantPaiement] = useState('')
  const [modePaiement, setModePaiement] = useState(MODES_PAIEMENT[0])
  const [articleId, setArticleId] = useState('')
  const [quantiteArticle, setQuantiteArticle] = useState('1')
  const [prestationId, setPrestationId] = useState('')
  const [quantitePrestation, setQuantitePrestation] = useState('1')
  const [ressourceId, setRessourceId] = useState('')
  const [debutCreneau, setDebutCreneau] = useState(defaultDebut)

  if (!sejour || !folio) return null

  const selectedPrestation = prestations.find((p) => String(p.id) === prestationId) ?? null
  const ressourcesCompatibles = selectedPrestation
    ? ressources.filter((r) => r.type === selectedPrestation.type)
    : []

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  return (
    <div className="mt-4 border-t border-slate-200 pt-4">
      <h4 className="mb-2 text-sm font-semibold text-slate-800">
        Folio · {sejour.client_nom}
      </h4>
      {error && <p className="mb-2 text-sm text-red-600">{error}</p>}

      <ul className="mb-2 space-y-1 text-xs text-slate-600">
        {folio.lignes.map((ligne) => (
          <li key={ligne.id} className="flex justify-between">
            <span>{ligne.libelle}</span>
            <span>{ligne.montant_total}</span>
          </li>
        ))}
        {folio.paiements.map((paiement) => (
          <li key={`p-${paiement.id}`} className="flex justify-between text-emerald-700">
            <span>Paiement ({paiement.mode_paiement})</span>
            <span>-{paiement.montant}</span>
          </li>
        ))}
      </ul>
      <div className="mb-3 flex justify-between text-sm font-semibold text-slate-800">
        <span>Solde</span>
        <span>{folio.solde}</span>
      </div>

      {folio.statut === 'OUVERT' && (
        <div className="space-y-3">
          {articles.length > 0 && (
            <div className="flex gap-2">
              <select
                className="w-1/2 rounded border border-slate-300 px-2 py-1 text-xs"
                value={articleId}
                onChange={(e) => setArticleId(e.target.value)}
              >
                <option value="">— Article boutique —</option>
                {articles.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.nom} ({a.prix_vente})
                  </option>
                ))}
              </select>
              <input
                placeholder="Qté"
                className="w-1/4 rounded border border-slate-300 px-2 py-1 text-xs"
                value={quantiteArticle}
                onChange={(e) => setQuantiteArticle(e.target.value)}
              />
              <button
                onClick={() =>
                  void runAction(async () => {
                    await sellArticle.mutateAsync({
                      articleId: Number(articleId),
                      quantite: quantiteArticle,
                      folio: folio.id,
                    })
                    setArticleId('')
                    setQuantiteArticle('1')
                  })
                }
                disabled={sellArticle.isPending || !articleId || !quantiteArticle}
                className="rounded bg-indigo-600 px-2 py-1 text-xs text-white disabled:opacity-50"
              >
                Vendre
              </button>
            </div>
          )}

          {prestations.length > 0 && (
            <div className="space-y-2 rounded border border-slate-200 p-2">
              <select
                className="w-full rounded border border-slate-300 px-2 py-1 text-xs"
                value={prestationId}
                onChange={(e) => {
                  setPrestationId(e.target.value)
                  setRessourceId('')
                }}
              >
                <option value="">— Activité (piscine, spa, massage...) —</option>
                {prestations.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.nom} ({p.prix})
                  </option>
                ))}
              </select>

              {selectedPrestation && !selectedPrestation.necessite_creneau && (
                <div className="flex gap-2">
                  <input
                    placeholder="Qté"
                    className="w-1/4 rounded border border-slate-300 px-2 py-1 text-xs"
                    value={quantitePrestation}
                    onChange={(e) => setQuantitePrestation(e.target.value)}
                  />
                  <button
                    onClick={() =>
                      void runAction(async () => {
                        await vendrePrestation.mutateAsync({
                          prestationId: selectedPrestation.id,
                          quantite: quantitePrestation,
                          folio: folio.id,
                        })
                        setPrestationId('')
                        setQuantitePrestation('1')
                      })
                    }
                    disabled={vendrePrestation.isPending || !quantitePrestation}
                    className="flex-1 rounded bg-indigo-600 px-2 py-1 text-xs text-white disabled:opacity-50"
                  >
                    Vendre
                  </button>
                </div>
              )}

              {selectedPrestation && selectedPrestation.necessite_creneau && (
                <div className="space-y-2">
                  <select
                    className="w-full rounded border border-slate-300 px-2 py-1 text-xs"
                    value={ressourceId}
                    onChange={(e) => setRessourceId(e.target.value)}
                  >
                    <option value="">— Ressource —</option>
                    {ressourcesCompatibles.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.nom}
                      </option>
                    ))}
                  </select>
                  <input
                    type="datetime-local"
                    className="w-full rounded border border-slate-300 px-2 py-1 text-xs"
                    value={debutCreneau}
                    onChange={(e) => setDebutCreneau(e.target.value)}
                  />
                  <button
                    onClick={() =>
                      void runAction(async () => {
                        await reserverCreneau.mutateAsync({
                          prestation: selectedPrestation.id,
                          ressource: Number(ressourceId),
                          folio: folio.id,
                          debut: debutCreneau,
                        })
                        setPrestationId('')
                        setRessourceId('')
                      })
                    }
                    disabled={reserverCreneau.isPending || !ressourceId || !debutCreneau}
                    className="w-full rounded bg-indigo-600 px-2 py-1 text-xs text-white disabled:opacity-50"
                  >
                    Réserver le créneau
                  </button>
                </div>
              )}
            </div>
          )}

          <div className="flex gap-2">
            <input
              placeholder="Libellé (ex: Minibar)"
              className="w-1/2 rounded border border-slate-300 px-2 py-1 text-xs"
              value={libelle}
              onChange={(e) => setLibelle(e.target.value)}
            />
            <input
              placeholder="Montant"
              className="w-1/3 rounded border border-slate-300 px-2 py-1 text-xs"
              value={montantLigne}
              onChange={(e) => setMontantLigne(e.target.value)}
            />
            <button
              onClick={() =>
                void runAction(async () => {
                  await addLine.mutateAsync({ folioId: folio.id, libelle, montant_unitaire: montantLigne })
                  setLibelle('')
                  setMontantLigne('')
                })
              }
              disabled={addLine.isPending || !libelle || !montantLigne}
              className="rounded bg-slate-700 px-2 py-1 text-xs text-white disabled:opacity-50"
            >
              +Charge
            </button>
          </div>

          <div className="flex gap-2">
            <select
              className="w-1/2 rounded border border-slate-300 px-2 py-1 text-xs"
              value={modePaiement}
              onChange={(e) => setModePaiement(e.target.value)}
            >
              {MODES_PAIEMENT.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
            <input
              placeholder="Montant"
              className="w-1/3 rounded border border-slate-300 px-2 py-1 text-xs"
              value={montantPaiement}
              onChange={(e) => setMontantPaiement(e.target.value)}
            />
            <button
              onClick={() =>
                void runAction(async () => {
                  await addPayment.mutateAsync({
                    folioId: folio.id,
                    montant: montantPaiement,
                    mode_paiement: modePaiement,
                  })
                  setMontantPaiement('')
                })
              }
              disabled={addPayment.isPending || !montantPaiement}
              className="rounded bg-emerald-600 px-2 py-1 text-xs text-white disabled:opacity-50"
            >
              +Paiement
            </button>
          </div>

          <button
            onClick={() => void runAction(() => checkOut.mutateAsync(sejour.id))}
            disabled={checkOut.isPending}
            className="w-full rounded bg-slate-800 px-3 py-2 text-sm font-medium text-white hover:bg-slate-900 disabled:opacity-50"
          >
            Check-out
          </button>
        </div>
      )}
    </div>
  )
}
