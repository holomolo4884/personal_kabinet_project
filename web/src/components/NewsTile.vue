<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useNewsStore } from '../stores/news'
import { useSessionStore } from '../stores/session'
import TileShell from './TileShell.vue'

const news = useNewsStore()
const session = useSessionStore()

// source_id -> отображаемое имя (имена берутся из bootstrap.sources)
const sourceNames = computed(() => {
  const map = new Map<string, string>()
  for (const s of session.data?.sources ?? []) map.set(s.id, s.name)
  return map
})

function sourceName(articleSourceId: string): string {
  return sourceNames.value.get(articleSourceId) ?? articleSourceId
}

// Текущие интересы в человекочитаемых подписях
const interestsHint = computed(() => {
  const labels = (session.data?.interests ?? [])
    .filter((i) => news.interestsUsed.includes(i.tag))
    .map((i) => i.label)
  return labels.length ? labels.join(', ') : 'общая подборка (интересы не выбраны)'
})

const signalInProgress = ref<string | null>(null)

async function signal(articleId: number, signalType: 'interesting' | 'not_interesting') {
  signalInProgress.value = `${articleId}-${signalType}`
  await news.signal(articleId, signalType)
  signalInProgress.value = null
}

function refreshNews() {
  news.refresh()
}

onMounted(() => {
  if (!news.articles.length) {
    news.load()
  }
})

const isLoading = computed(() => news.loading)
const hasError = computed(() => !!news.error)
const isEmpty = computed(() => !news.loading && !news.articles.length)
</script>

<template>
  <TileShell title="Новости" :span="12">
    <!-- Loading state -->
    <div v-if="isLoading" class="space-y-3">
      <div v-for="n in 3" :key="n" class="animate-pulse rounded-lg bg-white/5 h-24" />
    </div>

    <!-- Error state -->
    <div v-else-if="hasError" class="rounded-lg border border-rose-500/30 bg-rose-950/20 p-4">
      <p class="text-sm text-rose-300 mb-3">{{ news.error }}</p>
      <button
        @click="refreshNews"
        class="px-4 py-2 bg-accent hover:bg-accent/80 rounded-lg text-sm font-medium transition-colors text-ink-950"
      >
        Повторить
      </button>
    </div>

    <!-- Empty state -->
    <div v-else-if="isEmpty" class="text-center py-8">
      <p class="text-zinc-500 mb-3">Новостей пока нет</p>
      <button
        @click="refreshNews"
        class="px-4 py-2 bg-accent hover:bg-accent/80 rounded-lg text-sm font-medium transition-colors text-ink-950"
      >
        Загрузить
      </button>
    </div>

    <!-- News list -->
    <div v-else class="space-y-3">
      <p class="text-xs text-zinc-500">
        Подборка по интересам: <span class="text-amber-500/80">{{ interestsHint }}</span>
      </p>
      
      <div
        v-for="article in news.articles"
        :key="article.id"
        class="rounded-xl border border-white/5 bg-ink-900/50 p-4 hover:border-amber-500/30 transition-all hover:bg-ink-800/40 group"
      >
        <!-- Title and source -->
        <div class="flex items-start justify-between gap-4 mb-2">
          <h3 class="text-base font-medium text-white leading-snug group-hover:text-amber-500 transition-colors">
            {{ article.title }}
          </h3>
          <span class="text-xs text-zinc-500 whitespace-nowrap flex-shrink-0 bg-zinc-800/50 px-2 py-0.5 rounded">
            {{ sourceName(article.source_id) }}
          </span>
        </div>

        <!-- Summary -->
        <p v-if="article.summary" class="text-sm text-zinc-400 mb-3 leading-relaxed">
          {{ article.summary }}
        </p>

        <!-- Reasons (why this news is shown) -->
        <div v-if="article.reasons && article.reasons.length" class="mb-3">
          <p class="text-[10px] uppercase tracking-wider text-zinc-600 mb-1 font-semibold">Анализ выбора:</p>
          <div class="flex flex-wrap gap-1.5">
            <span
              v-for="(reason, idx) in article.reasons"
              :key="idx"
              class="px-2 py-0.5 bg-amber-950/20 text-amber-500/70 border border-amber-500/10 rounded text-xs"
            >
              {{ reason }}
            </span>
          </div>
        </div>

        <!-- Actions -->
        <div class="flex items-center gap-2 pt-2 border-t border-white/5">
          <button
            @click="signal(article.id, 'interesting')"
            :disabled="signalInProgress === `${article.id}-interesting`"
            class="px-3 py-1.5 bg-emerald-950/20 hover:bg-emerald-900/30 text-emerald-400 border border-emerald-500/10 rounded text-xs font-medium transition-colors disabled:opacity-50"
          >
            Интересно
          </button>
          <button
            @click="signal(article.id, 'not_interesting')"
            :disabled="signalInProgress === `${article.id}-not_interesting`"
            class="px-3 py-1.5 bg-rose-950/20 hover:bg-rose-900/30 text-rose-400 border border-rose-500/10 rounded text-xs font-medium transition-colors disabled:opacity-50"
          >
            Не интересно
          </button>
          <a
            :href="article.url"
            target="_blank"
            rel="noopener noreferrer"
            class="ml-auto px-3 py-1.5 bg-zinc-800/50 hover:bg-zinc-700/50 text-white rounded text-xs font-medium transition-colors border border-white/5"
          >
            Открыть оригинал ↗
          </a>
        </div>
      </div>
    </div>
  </TileShell>
</template>
