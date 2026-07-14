import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../../api/client'
import { useAuth } from '../../app/AuthContext'
import { useHotel } from '../../app/HotelContext'
import { Card } from '../../components/Card'
import { PageHeader } from '../../components/PageHeader'
import { useArticles, useCreateArticle, useReceiveStock } from './api'

const CAN_MANAGE_CATALOG = ['ADMIN', 'DIRECTION']

export function BoutiquePage() {
  const { user } = useAuth()
  const canManage = user ? CAN_MANAGE_CATALOG.includes(user.role) : false
  const { currentHotelId } = useHotel()
  const { data: articles = [], isLoading } = useArticles(currentHotelId, 'BOUTIQUE')
  const createArticle = useCreateArticle()
  const receiveStock = useReceiveStock()
  const [error, setError] = useState<string | null>(null)

  const [code, setCode] = useState('')
  const [nom, setNom] = useState('')
  const [prixVente, setPrixVente] = useState('')
  const [receptions, setReceptions] = useState<Record<number, string>>({})

  const runAction = async (fn: () => Promise<unknown>) => {
    setError(null)
    try {
      await fn()
    } catch (err) {
      setError(err instanceof ApiError ? String(err.detail ?? err.message) : 'Une erreur est survenue.')
    }
  }

  const handleCreate = (event: FormEvent) => {
    event.preventDefault()
    if (!currentHotelId) return
    void runAction(async () => {
      await createArticle.mutateAsync({ hotel: currentHotelId, code, nom, prix_vente: prixVente })
      setCode('')
      setNom('')
      setPrixVente('')
    })
  }

  const handleReceive = (articleId: number) => {
    const quantite = receptions[articleId]
    if (!quantite) return
    void runAction(async () => {
      await receiveStock.mutateAsync({ articleId, quantite })
      setReceptions((prev) => ({ ...prev, [articleId]: '' }))
    })
  }

  if (isLoading) return <p className="text-slate-500">Chargement de la boutique…</p>

  return (
    <div>
      <PageHeader title="Boutique" subtitle="Catalogue et stock des articles en vente" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_320px]">
        <Card>
        {error && <p className="mb-3 text-sm text-red-600">{error}</p>}
        <table className="w-full border-collapse text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-left text-xs font-medium uppercase tracking-wide text-slate-500">
              <th className="px-3 py-2">Article</th>
              <th className="px-3 py-2">Prix</th>
              <th className="px-3 py-2">Stock</th>
              <th className="px-3 py-2">Réceptionner</th>
            </tr>
          </thead>
          <tbody>
            {articles.map((article) => (
              <tr key={article.id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="px-3 py-2">
                  {article.nom} <span className="text-xs text-slate-400">({article.code})</span>
                </td>
                <td className="px-3 py-2">{article.prix_vente}</td>
                <td className="px-3 py-2">
                  {article.stock_actuel} {article.unite}
                </td>
                <td className="px-3 py-2">
                  {canManage ? (
                    <div className="flex gap-2">
                      <input
                        className="w-20 rounded border border-slate-300 px-2 py-1 text-xs"
                        placeholder="Qté"
                        value={receptions[article.id] ?? ''}
                        onChange={(e) =>
                          setReceptions((prev) => ({ ...prev, [article.id]: e.target.value }))
                        }
                      />
                      <button
                        onClick={() => handleReceive(article.id)}
                        disabled={receiveStock.isPending || !receptions[article.id]}
                        className="rounded bg-slate-700 px-2 py-1 text-xs font-medium text-white disabled:opacity-50"
                      >
                        +Stock
                      </button>
                    </div>
                  ) : (
                    <span className="text-xs text-slate-300">—</span>
                  )}
                </td>
              </tr>
            ))}
            {articles.length === 0 && (
              <tr>
                <td colSpan={4} className="px-3 py-4 text-center text-slate-400">
                  Aucun article.
                </td>
              </tr>
            )}
          </tbody>
        </table>
        <p className="mt-3 text-xs text-slate-400">
          La vente d'un article se fait depuis le folio d'une chambre occupée.
        </p>
        </Card>

        {canManage && (
          <form onSubmit={handleCreate} className="h-fit">
          <Card title="Nouvel article" className="space-y-3">

          <label className="block text-xs text-slate-500">Code</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            required
          />

          <label className="block text-xs text-slate-500">Nom</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={nom}
            onChange={(e) => setNom(e.target.value)}
            required
          />

          <label className="block text-xs text-slate-500">Prix de vente</label>
          <input
            className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
            value={prixVente}
            onChange={(e) => setPrixVente(e.target.value)}
            required
          />

          <button
            type="submit"
            disabled={createArticle.isPending}
            className="w-full rounded bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            Créer l'article
          </button>
          </Card>
          </form>
        )}
      </div>
    </div>
  )
}
