<script setup lang="ts">
import { useSessionStore } from '../stores/session'
import TileShell from './TileShell.vue'

const store = useSessionStore()
</script>

<template>
  <TileShell title="Параметры адаптации" hint="дефолты, скоро слайдеры" :span="12">
    <div class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
      <div v-for="(range, key) in store.data?.params.ranges" :key="key"
        class="rounded-lg bg-ink-900 px-3 py-2">
        <div class="text-xs text-slate-400">{{ range[3] }}</div>
        <div class="text-lg font-semibold tabular-nums">
          {{ store.data?.params.values[key]?.toFixed(2) }}
          <span class="text-xs font-normal text-slate-500">
            ({{ range[0] }}…{{ range[1] }})
          </span>
        </div>
      </div>
    </div>
    <div class="mt-4 flex flex-wrap gap-2">
      <button @click="store.reset('deltas')" class="rounded-lg border border-white/10 px-3 py-1.5 text-xs hover:border-accent">Сбросить оценки</button>
      <button @click="store.reset('learning')" class="rounded-lg border border-white/10 px-3 py-1.5 text-xs hover:border-accent">Сбросить обучение</button>
      <button @click="store.reset('all')" class="rounded-lg border border-rose-500/40 px-3 py-1.5 text-xs text-rose-300 hover:border-rose-400">Сбросить всё</button>
    </div>
  </TileShell>
</template>