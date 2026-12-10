<script setup lang="ts">
import { computed } from 'vue'
import { heatClass } from '../lib/colors'
import { WEEKDAYS, addDays, dayLabel, monthLabel, monthStart, weekdayIndex } from '../lib/dates'
import { useHabitsStore } from '../stores/habits'
import { useSessionStore } from '../stores/session'
import HeatmapStrip from './HeatmapStrip.vue'
import TileShell from './TileShell.vue'

const session = useSessionStore()
const habits = useHabitsStore()

const anchor = computed(() => session.profile?.selected_date ?? '')
const today = computed(() => session.profile?.today ?? '')

const grid = computed(() => {
  if (!habits.month || !today.value) return []
  const first = monthStart(habits.month)
  const start = addDays(first, -weekdayIndex(first))
  return Array.from({ length: 42 }, (_, i) => {
    const iso = addDays(start, i)
    const cell = habits.cellMap[iso]
    return {
      iso,
      number: Number(iso.slice(8, 10)),
      inMonth: iso.slice(0, 7) === habits.month,
      isToday: iso === today.value,
      isSelected: iso === anchor.value,
      heat: cell ? heatClass(cell.scheduled, cell.done, cell.future) : 'bg-ink-900',
      title: cell ? `${dayLabel(iso)}: ${cell.done} из ${cell.scheduled}` : dayLabel(iso),
    }
  })
})

function pick(iso: string) {
  session.saveProfile({ selected_date: iso })
}
function move(delta: number) {
  if (!habits.month) return
  habits.setMonth(
    addDays(monthStart(habits.month), delta * 31).slice(0, 7),
    anchor.value,
    today.value,
  )
}
function goToday() {
  habits.month = today.value.slice(0, 7)
  session.saveProfile({ selected_date: today.value })
}
</script>

<template>
  <TileShell title="Календарь" hint="выбор дня" :span="4">
    <div v-if="!session.profile" class="h-64 animate-pulse rounded-lg bg-ink-900" />
    <template v-else>
      <div class="mb-3 flex items-center justify-between gap-2">
        <button class="rounded-lg bg-ink-900 px-2.5 py-1 hover:bg-ink-700" @click="move(-1)">←</button>
        <span class="text-sm font-medium">{{ monthLabel(habits.month) }}</span>
        <button class="rounded-lg bg-ink-900 px-2.5 py-1 hover:bg-ink-700" @click="move(1)">→</button>
      </div>

      <div class="mb-1 grid grid-cols-7 gap-1 text-center text-[10px] text-slate-500">
        <span v-for="w in WEEKDAYS" :key="w">{{ w }}</span>
      </div>

      <div class="grid grid-cols-7 gap-1">
        <button
          v-for="c in grid"
          :key="c.iso"
          :title="c.title"
          class="relative aspect-square rounded-md text-[11px] transition"
          :class="[
            c.heat,
            c.inMonth ? 'text-slate-200' : 'text-slate-600',
            c.isSelected ? 'ring-2 ring-accent' : 'hover:ring-1 hover:ring-white/25',
          ]"
          @click="pick(c.iso)"
        >
          {{ c.number }}
          <span
            v-if="c.isToday"
            class="absolute bottom-0.5 left-1/2 h-1 w-1 -translate-x-1/2 rounded-full bg-accent-soft"
          />
        </button>
      </div>

      <button
        class="mt-3 w-full rounded-lg border border-white/10 px-3 py-1.5 text-xs text-slate-400 hover:border-accent"
        @click="goToday"
      >
        Сегодня · {{ dayLabel(today) }}
      </button>

      <div class="mt-4 border-t border-white/10 pt-4">
        <HeatmapStrip :cells="habits.history?.cells ?? []" :today="today" />
      </div>

      <p v-if="habits.day" class="mt-3 text-xs text-slate-400">
        {{ dayLabel(habits.day.selected_date) }}: выполнено {{ habits.day.summary.done }}
        из {{ habits.day.summary.scheduled }} по расписанию
      </p>
    </template>
  </TileShell>
</template>