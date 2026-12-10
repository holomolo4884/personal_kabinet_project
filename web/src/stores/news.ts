import { defineStore } from 'pinia'
import { api } from '../api/client'
import type { Article } from '../types'

interface NewsState {
  articles: Article[]
  interestsUsed: string[]
  loading: boolean
  error: string | null
}

export const useNewsStore = defineStore('news', {
  state: (): NewsState => ({
    articles: [],
    interestsUsed: [],
    loading: false,
    error: null,
  }),

  actions: {
    async load() {
      this.loading = true
      this.error = null
      try {
        const response = await api.news()
        this.articles = response.articles
        this.interestsUsed = response.interests_used ?? []
      } catch (err) {
        this.error = err instanceof Error ? err.message : 'Не удалось загрузить новости'
      } finally {
        this.loading = false
      }
    },

    async refresh() {
      await this.load()
    },

    async signal(articleId: number, signalType: 'interesting' | 'not_interesting') {
      try {
        await api.signal(articleId, signalType)
        await this.load() // Reload to get updated rankings
      } catch (err) {
        console.error('Failed to send signal:', err)
      }
    },
  },
})
