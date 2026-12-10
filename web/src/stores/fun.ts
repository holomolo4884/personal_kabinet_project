import { defineStore } from 'pinia'
import { api } from '../api/client'
import type { FunDay, FunKind } from '../types'

export const useFunStore = defineStore('fun', {
  state: () => ({
    data: null as FunDay | null,
    loading: true,
    drawing: null as FunKind | null,
    error: null as string | null,
  }),
  actions: {
    async load(day?: string) {
      this.loading = this.data === null
      this.error = null
      try {
        this.data = await api.funDay(day)
      } catch (e) {
        this.error = e instanceof Error ? e.message : 'Не удалось загрузить'
      } finally {
        this.loading = false
      }
    },
    async draw(kind: FunKind, day?: string) {
      this.drawing = kind
      this.error = null
      try {
        this.data = await api.funDraw(kind, day)
      } catch (e) {
        this.error = e instanceof Error ? e.message : 'Не удалось получить результат'
      } finally {
        this.drawing = null
      }
    },
  },
})
