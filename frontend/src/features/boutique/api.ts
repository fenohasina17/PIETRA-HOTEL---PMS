import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGetList, apiPost } from '../../api/client'
import type { Article } from '../../api/types'

export function useArticles(hotelId: number | null, categorie?: string) {
  return useQuery({
    queryKey: ['articles', hotelId, categorie],
    queryFn: () =>
      apiGetList<Article>(
        `/boutique/articles/?hotel=${hotelId}${categorie ? `&categorie=${categorie}` : ''}`,
      ),
    enabled: hotelId !== null,
  })
}

export interface NewArticleInput {
  hotel: number
  code: string
  nom: string
  prix_vente: string
  unite?: string
}

export function useCreateArticle() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: NewArticleInput) => apiPost<Article>('/boutique/articles/', input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['articles'] }),
  })
}

export function useReceiveStock() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ articleId, quantite }: { articleId: number; quantite: string }) =>
      apiPost<Article>(`/boutique/articles/${articleId}/receive/`, { quantite }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['articles'] }),
  })
}

export function useSellArticle() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      articleId,
      quantite,
      folio,
    }: {
      articleId: number
      quantite: string
      folio: number
    }) => apiPost<Article>(`/boutique/articles/${articleId}/sell/`, { quantite, folio }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['articles'] })
      queryClient.invalidateQueries({ queryKey: ['folio'] })
    },
  })
}
