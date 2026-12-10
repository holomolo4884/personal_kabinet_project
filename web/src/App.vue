<script setup lang="ts">
import { onMounted, watch } from 'vue'
import CalendarTile from './components/CalendarTile.vue'
import EntertainmentTile from './components/EntertainmentTile.vue'
import NewsTile from './components/NewsTile.vue'
import AdaptationPanel from './components/AdaptationPanel.vue'
import HabitsTile from './components/HabitsTile.vue'
import InterestsTile from './components/InterestsTile.vue'
import ParamsTile from './components/ParamsTile.vue'
import ProfileTile from './components/ProfileTile.vue'
import { useFunStore } from './stores/fun'
import { useHabitsStore } from './stores/habits'
import { useSessionStore } from './stores/session'

const session = useSessionStore()
const habits = useHabitsStore()
const fun = useFunStore()

onMounted(async () => {
  await session.load()
  const p = session.profile
  if (p) await Promise.all([habits.refresh(p.selected_date, p.today), fun.load(p.selected_date)])
})

watch(
  () => session.profile?.selected_date,
  async (next, prev) => {
    if (!next || next === prev) return
    const today = session.profile?.today ?? next
    habits.month = next.slice(0, 7)
    await Promise.all([habits.refresh(next, today), fun.load(next)])
  },
)
</script>

<template>
  <div class="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
    <header class="mb-6 flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-2xl font-semibold tracking-tight">Личный кабинет</h1>
        <p class="text-sm text-zinc-500">Привычки, календарь, развлечения и новости</p>
      </div>
      <div v-if="session.data" class="flex items-center gap-2 text-xs">
        <span class="rounded-full bg-white px-3 py-1 text-zinc-500">
          новости: {{ session.data.meta.news_mode }}
        </span>
        <span class="rounded-full bg-white px-3 py-1 text-zinc-500">
          v{{ session.data.meta.version }}
        </span>
      </div>
    </header>

    <p
      v-if="session.data?.meta.demo"
      class="mb-4 rounded-xl border border-amber-500/30 bg-amber-500/10 px-4 py-2 text-xs text-amber-200"
    >
      {{ session.data.meta.disclaimers.privacy }}
    </p>

    <div v-if="session.loading" class="grid grid-cols-1 gap-4 sm:grid-cols-12">
      <div v-for="n in 3" :key="n" class="tile col-span-1 h-56 animate-pulse sm:col-span-4" />
    </div>

    <div v-else-if="session.error" class="tile border-rose-500/40">
      <p class="text-sm text-rose-400">{{ session.error }}</p>
      <button class="mt-3 rounded-lg bg-accent px-3 py-1.5 text-sm text-ink-950" @click="session.load()">
        Повторить
      </button>
    </div>

    <div v-else class="grid grid-cols-1 gap-4 sm:grid-cols-12">
      <ProfileTile />
      <InterestsTile />
      <CalendarTile />
      <HabitsTile />
      <EntertainmentTile />
      <NewsTile />
      <AdaptationPanel />
      <ParamsTile />
    </div>

    <footer class="mt-8 space-y-1 text-[11px] leading-relaxed text-zinc-500">
      <p>{{ session.data?.meta.disclaimers.entertainment }}</p>
      <p>{{ session.data?.meta.disclaimers.news }}</p>
    </footer>
  </div>
</template>