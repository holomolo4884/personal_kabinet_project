<script setup lang="ts">
import { onMounted, ref } from 'vue'
import TileShell from './TileShell.vue'

interface AdaptEvent {
  id: number
  signal: string
  article_title: string
  changes: { tag: string; delta: number }[]
  reason: string
  created_at: string
}

const events = ref<AdaptEvent[]>([])

async function fetchEvents() {
  const r = await fetch('/api/adaptation/events')
  const data = await r.json()
  events.value = data.events
}

onMounted(fetchEvents)
</script>

<template>
  <TileShell title="История обучения" hint="почему лента меняется" :span="12">
    <div v-if="events.length === 0" class="text-sm text-zinc-500 italic">Журнал пуст. Начните взаимодействовать с новостями!</div>
    <div v-else class="space-y-3">
      <div v-for="e in events" :key="e.id" class="p-3 bg-zinc-800/50 rounded-lg border border-white/5">
        <p class="text-xs text-zinc-500">{{ new Date(e.created_at).toLocaleString() }}</p>
        <p class="text-sm font-medium text-white mt-1">Сигнал: {{ e.signal }} на статью "{{ e.article_title }}"</p>
        <div class="flex flex-wrap gap-2 mt-2">
            <div v-for="ch in e.changes" :key="ch.tag" class="px-2 py-1 rounded bg-slate-800 text-xs">
                {{ ch.tag }}: <span :class="ch.delta > 0 ? 'text-emerald-400' : 'text-rose-400'">{{ ch.delta > 0 ? '+' : '' }}{{ ch.delta }}</span>
            </div>
        </div>
      </div>
    </div>
  </TileShell>
</template>
