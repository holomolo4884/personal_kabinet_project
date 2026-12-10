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

// Текущие интересы в человекочитаемых подписях (из bootstrap.interests)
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
      <div v-for="n in 3" :key="n" class="animate-pulse rounded-lg bg-slate-700/50 h-24" />
    </div>

    <!-- Error state -->
    <div v-else-if="hasError" class="rounded-lg border border-rose-500/30 bg-rose-950/20 p-4">
      <p class="text-sm text-rose-300 mb-3">{{ news.error }}</p>
      <button
        @click="refreshNews"
        class="px-4 py-2 bg-accent hover:bg-accent/80 rounded-lg text-sm font-medium transition-colors"
      >
        Повторить
      </button>
    </div>

    <!-- Empty state -->
    <div v-else-if="isEmpty" class="text-center py-8">
      <p class="text-slate-400 mb-3">Новостей пока нет</p>
      <button
        @click="refreshNews"
        class="px-4 py-2 bg-accent hover:bg-accent/80 rounded-lg text-sm font-medium transition-colors"
      >
        Загрузить
      </button>
    </div>

    <!-- News list -->
    <div v-else class="space-y-3">
      <p class="text-xs text-slate-500">
        Подборка по интересам: <span class="text-slate-300">{{ interestsHint }}</span>
      </p>
      <div
        v-for="article in news.articles"
        :key="article.id"
        class="rounded-lg border border-slate-700/50 bg-slate-800/30 p-4 hover:border-slate-600/50 transition-colors"
      >
        <!-- Title and source -->
        <div class="flex items-start justify-between gap-4 mb-2">
          <h3 class="text-base font-medium text-slate-100 leading-snug">
            {{ article.title }}
          </h3>
          <span class="text-xs text-slate-500 whitespace-nowrap flex-shrink-0">
            {{ sourceName(article.source_id) }}
          </span>
        </div>

        <!-- Summary -->
        <p v-if="article.summary" class="text-sm text-slate-400 mb-3 leading-relaxed">
          {{ article.summary }}
        </p>

        <!-- Reasons (why this news is shown) -->
        <div v-if="article.reasons && article.reasons.length" class="mb-3">
          <p class="text-xs text-slate-500 mb-1">Почему эта новость:</p>
          <div class="flex flex-wrap gap-1.5">
            <span
              v-for="(reason, idx) in article.reasons"
              :key="idx"
              class="px-2 py-0.5 bg-indigo-950/40 text-indigo-300 rounded text-xs"
            >
              {{ reason }}
            </span>
          </div>
        </div>

        <!-- Actions -->
        <div class="flex items-center gap-2">
          <button
            @click="signal(article.id, 'interesting')"
            :disabled="signalInProgress === `${article.id}-interesting`"
            class="px-3 py-1.5 bg-emerald-950/40 hover:bg-emerald-900/50 text-emerald-300 rounded text-xs font-medium transition-colors disabled:opacity-50"
          >
            Интересно
          </button>
          <button
            @click="signal(article.id, 'not_interesting')"
            :disabled="signalInProgress === `${article.id}-not_interesting`"
            class="px-3 py-1.5 bg-rose-950/40 hover:bg-rose-900/50 text-rose-300 rounded text-xs font-medium transition-colors disabled:opacity-50"
          >
            Не интересно
          </button>
          <a
            :href="article.url"
            target="_blank"
            rel="noopener noreferrer"
            class="ml-auto px-3 py-1.5 bg-slate-700/50 hover:bg-slate-600/50 text-slate-200 rounded text-xs font-medium transition-colors"
          >
            Открыть ↗
          </a>
        </div>
      </div>
    </div>
  </TileShell>
</template>