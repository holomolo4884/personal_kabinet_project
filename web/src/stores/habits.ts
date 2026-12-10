import { defineStore } from 'pinia'
import { api, ApiError } from '../api/client'
import { addDays, maxIso, minIso, monthEnd, monthKey, monthStart } from '../lib/dates'
import type { Day, HabitCreatePayload, History } from '../types'
import { useSessionStore } from './session'

const HEAT_DAYS = 120

export const useHabitsStore = defineStore('habits', {
  state: () => ({
    day: null as Day | null,
    history: null as History | null,
    month: '' as string,
    loadingDay: false,
    loadingHistory: false,
    creating: false,
    pending: [] as number[],
    error: null as string | null,
    fieldError: null as { field: string; message: string } | null,
  }),
  getters: {
    scheduledHabits: (s) => (s.day?.habits ?? []).filter((h) => h.scheduled),
    bonusHabits: (s) => (s.day?.habits ?? []).filter((h) => !h.scheduled),
    cellMap: (s) => {
      const map: Record<string, { scheduled: number; done: number; future: boolean }> = {}
      for (const c of s.history?.cells ?? []) {
        map[c.day] = { scheduled: c.scheduled, done: c.done, future: c.future }
      }
      return map
    },
  },
  actions: {
    range(anchor: string, today: string): [string, string] {
      const key = this.month || monthKey(anchor)
      const from = addDays(minIso(monthStart(key), addDays(today, -(HEAT_DAYS - 1))), -7)
      const to = addDays(maxIso(monthEnd(key), today, anchor), 7)
      return [from, to]
    },
    async refresh(anchor: string, today: string) {
      if (!this.month) this.month = monthKey(anchor)
      const [from, to] = this.range(anchor, today)
      await Promise.all([this.loadDay(anchor), this.loadHistory(from, to)])
    },
    async loadDay(date: string) {
      this.loadingDay = true
      this.error = null
      try {
        this.day = await api.day(date)
      } catch (e) {
        this.error = e instanceof Error ? e.message : 'Не удалось загрузить день'
      } finally {
        this.loadingDay = false
      }
    },
    async loadHistory(from: string, to: string) {
      this.loadingHistory = true
      try {
        this.history = await api.history(from, to)
      } catch (e) {
        this.error = e instanceof Error ? e.message : 'Не удалось загрузить историю'
      } finally {
        this.loadingHistory = false
      }
    },
    async setMonth(key: string, anchor: string, today: string) {
      this.month = key
      const [from, to] = this.range(anchor, today)
      await this.loadHistory(from, to)
    },
    async toggle(habitId: number, done: boolean) {
      const date = this.day?.selected_date
      if (!date) return
      const habit = this.day?.habits.find((h) => h.id === habitId)
      if (habit) habit.done = done // оптимистично
      this.pending = [...this.pending, habitId]
      try {
        this.day = await api.setLog(habitId, date, done)
        const session = useSessionStore()
        const today = this.day.today
        const anchor = session.profile?.selected_date ?? today
        const [from, to] = this.range(anchor, today)
        await this.loadHistory(from, to)
      } catch (e) {
        if (habit) habit.done = !done
        this.error = e instanceof ApiError ? e.message : 'Не удалось сохранить отметку'
      } finally {
        this.pending = this.pending.filter((id) => id !== habitId)
      }
    },
    async create(payload: HabitCreatePayload) {
      this.creating = true
      this.fieldError = null
      try {
        await api.createHabit(payload)
        const session = useSessionStore()
        const today = this.day?.today ?? session.profile?.today ?? ''
        const anchor = session.profile?.selected_date ?? today
        await this.refresh(anchor, today)
        return true
      } catch (e) {
        if (e instanceof ApiError && e.field) {
          this.fieldError = { field: e.field, message: e.message }
        } else {
          this.error = e instanceof Error ? e.message : 'Не удалось создать привычку'
        }
        return false
      } finally {
        this.creating = false
      }
    },
    async remove(habitId: number) {
      this.pending = [...this.pending, habitId]
      try {
        await api.deleteHabit(habitId)
        const session = useSessionStore()
        const today = this.day?.today ?? session.profile?.today ?? ''
        const anchor = session.profile?.selected_date ?? today
        await this.refresh(anchor, today)
      } catch (e) {
        this.error = e instanceof Error ? e.message : 'Не удалось удалить привычку'
      } finally {
        this.pending = this.pending.filter((id) => id !== habitId)
      }
    },
  },
})