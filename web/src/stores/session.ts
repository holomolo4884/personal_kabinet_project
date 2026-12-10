import { defineStore } from 'pinia'
import { api, ApiError } from '../api/client'
import type { Bootstrap } from '../types'

export const useSessionStore = defineStore('session', {
  state: () => ({
    data: null as Bootstrap | null,
    loading: true,
    error: null as string | null,
    fieldError: null as { field: string; message: string } | null,
    busy: false,
  }),
  getters: {
    profile: (s) => s.data?.profile ?? null,
    interests: (s) => s.data?.interests ?? [],
    selectedTags: (s) => (s.data?.interests ?? []).map((i) => i.tag),
  },
  actions: {
    async load() {
      this.loading = true
      this.error = null
      try {
        this.data = await api.bootstrap()
      } catch (e) {
        this.error = e instanceof Error ? e.message : 'Не удалось загрузить данные'
      } finally {
        this.loading = false
      }
    },
    async saveProfile(payload: Record<string, unknown>) {
      this.busy = true
      this.fieldError = null
      try {
        const { profile } = await api.patchProfile(payload)
        if (this.data) this.data.profile = profile
        return true
      } catch (e) {
        if (e instanceof ApiError && e.field) this.fieldError = { field: e.field, message: e.message }
        else this.error = e instanceof Error ? e.message : 'Ошибка сохранения'
        return false
      } finally {
        this.busy = false
      }
    },
    async toggleInterest(tag: string) {
      const current = this.selectedTags
      const next = current.includes(tag) ? current.filter((t) => t !== tag) : [...current, tag]
      this.busy = true
      try {
        const { interests } = await api.putInterests(next)
        if (this.data) this.data.interests = interests
      } catch (e) {
        this.error = e instanceof Error ? e.message : 'Ошибка'
      } finally {
        this.busy = false
      }
    },
    async reset(scope: 'deltas' | 'learning' | 'all') {
      this.busy = true
      try {
        this.data = await api.reset(scope)
      } finally {
        this.busy = false
      }
    },
  },
})