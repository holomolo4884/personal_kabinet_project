<script setup lang="ts">
import { onMounted } from 'vue'
import { useSessionStore } from './stores/session'
import ProfileTile from './components/ProfileTile.vue'
import InterestsTile from './components/InterestsTile.vue'
import DayTile from './components/DayTile.vue'
import ParamsTile from './components/ParamsTile.vue'

const store = useSessionStore()
onMounted(() => store.load())
</script>

<template>
  <div class="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
    <header class="mb-6 flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-2xl font-semibold tracking-tight">Личный кабинет</h1>
        <p class="text-sm text-slate-400">Привычки, календарь, развлечения и новости</p>
      </div>
      <div v-if="store.data" class="flex items-center gap-2 text-xs">
        <span class="rounded-full bg-ink-800 px-3 py-1 text-slate-400">
          новости: {{ store.data.meta.news_mode }}
        </span>
        <span class="rounded-full bg-ink-800 px-3 py-1 text-slate-500">v{{ store.data.meta.version }}</span>
      </div>
    </header>

    <p v-if="store.data?.meta.demo" class="mb-4 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs text-amber-200">
      {{ store.data.meta.disclaimers.privacy }}
    </p>

    <div v-if="store.loading" class="grid grid-cols-12 gap-4">
      <div v-for="n in 3" :key="n" class="tile col-span-1 h-56 animate-pulse sm:col-span-4" />
    </div>

    <div v-else-if="store.error" class="tile border-rose-500/40">
      <p class="text-sm text-rose-300">{{ store.error }}</p>
      <button @click="store.load()" class="mt-3 rounded-lg bg-accent px-3 py-1.5 text-sm text-ink-950">
        Повторить
      </button>
    </div>

    <div v-else class="grid grid-cols-1 gap-4 sm:grid-cols-12">
      <ProfileTile />
      <InterestsTile />
      <DayTile />
      <ParamsTile />
    </div>

    <footer class="mt-8 space-y-1 text-[11px] leading-relaxed text-slate-500">
      <p>{{ store.data?.meta.disclaimers.entertainment }}</p>
      <p>{{ store.data?.meta.disclaimers.news }}</p>
    </footer>
  </div>
</template>