<script setup lang="ts">
import { useSessionStore } from '../stores/session'
import TileShell from './TileShell.vue'

const store = useSessionStore()

function shift(days: number) {
  const d = new Date(store.profile!.selected_date + 'T00:00:00')
  d.setDate(d.getDate() + days)
  store.saveProfile({ selected_date: d.toISOString().slice(0, 10) })
}
</script>

<template>
  <TileShell title="Выбранный день" hint="привязка отметок" :span="4">
    <div class="flex items-center gap-2">
      <button @click="shift(-1)" class="rounded-lg bg-ink-900 px-3 py-2 hover:bg-ink-700">←</button>
      <input type="date" :value="store.profile?.selected_date"
        @change="store.saveProfile({ selected_date: ($event.target as HTMLInputElement).value })"
        class="flex-1 rounded-lg border border-white/10 bg-ink-900 px-3 py-2 text-sm" />
      <button @click="shift(1)" class="rounded-lg bg-ink-900 px-3 py-2 hover:bg-ink-700">→</button>
    </div>
    <button @click="store.saveProfile({ selected_date: store.profile?.today })"
      class="mt-2 w-full rounded-lg border border-white/10 px-3 py-1.5 text-xs text-slate-400 hover:border-accent">
      Сегодня
    </button>
    <p class="mt-3 text-[11px] leading-snug text-slate-500">
      Отметки привычек, гороскоп, установка и карта дня относятся к этому дню.
      Календарь и привычки подключаются на следующем шаге.
    </p>
  </TileShell>
</template>