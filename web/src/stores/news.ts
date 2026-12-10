import { defineStore } from 'pinia'
import { api } from '../api/client'
import type { Article, BootstrapResponse } from '../types'

interface NewsState {
  articles: Article[]
  loading: boolean
  error: string | null
}

export const useNewsStore = defineStore('news', {
  state: (): NewsState => ({
    articles: [],
    loading: false,
    error: null,
  }),

  actions: {
    async load() {
      this.loading = true
      this.error = null
      try {
        const response: BootstrapResponse = await api.bootstrap()
        this.articles = response.news.articles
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