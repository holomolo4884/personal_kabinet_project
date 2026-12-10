<script setup lang="ts">
import { useSessionStore } from '../stores/session'
import TileShell from './TileShell.vue'

const store = useSessionStore()
const catalog = [
  ['tech', 'Технологии', '💻'], ['science', 'Наука', '🔬'], ['space', 'Космос', '🚀'],
  ['sport', 'Спорт', '⚽'], ['games', 'Игры', '🎮'], ['cinema', 'Кино', '🎬'],
  ['health', 'Здоровье', '🩺'], ['business', 'Бизнес', '📈'], ['travel', 'Путешествия', '🧭'],
  ['food', 'Еда', '🍜'], ['auto', 'Авто', '🚗'], ['culture', 'Культура', '📚'],
] as const
</script>

<template>
  <TileShell title="Интересы" hint="влияют на подборку" :span="4">
    <div class="flex flex-wrap gap-2">
      <button v-for="[tag, label, emoji] in catalog" :key="tag"
        :disabled="store.busy" @click="store.toggleInterest(tag)"
        class="rounded-full border px-3 py-1.5 text-xs transition"
        :class="store.selectedTags.includes(tag)
          ? 'border-accent bg-accent/20 text-accent-soft'
          : 'border-white/10 bg-ink-900 text-slate-400 hover:border-white/25'">
        {{ emoji }} {{ label }}
      </button>
    </div>

    <div v-if="store.interests.length" class="mt-4 space-y-1.5">
      <div v-for="i in store.interests" :key="i.tag"
        class="flex items-center justify-between rounded-lg bg-ink-900 px-3 py-2 text-xs">
        <span>{{ i.emoji }} {{ i.label }}</span>
        <span class="tabular-nums text-slate-400">
          приор {{ i.priority.toFixed(2) }}
          <span :class="i.delta > 0 ? 'text-emerald-400' : i.delta < 0 ? 'text-rose-400' : ''">
            {{ i.delta >= 0 ? '+' : '' }}{{ i.delta.toFixed(2) }}
          </span>
          = <b class="text-slate-200">{{ i.effective.toFixed(2) }}</b>
        </span>
      </div>
    </div>
    <p v-else class="mt-4 text-xs text-slate-500">Интересы не выбраны — подборка будет общей.</p>
  </TileShell>
</template>