<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useFunStore } from '../stores/fun'
import TileShell from './TileShell.vue'

const fun = useFunStore()

const DIE_FACES = ['⚀', '⚁', '⚂', '⚃', '⚄', '⚅']
const day = computed(() => fun.data)
const diceFace = computed(() =>
  day.value?.dice_face ? DIE_FACES[day.value.dice_face - 1] : null,
)

onMounted(() => {
  if (!fun.data) fun.load()
})
</script>

<template>
  <TileShell title="Развлечения" hint="развлекательный контент">
    <div v-if="fun.loading && !day" class="space-y-3">
      <div v-for="n in 3" :key="n" class="h-16 animate-pulse rounded-lg bg-slate-700/40" />
    </div>

    <div v-else-if="fun.error && !day" class="rounded-lg border border-rose-500/30 bg-rose-950/20 p-4">
      <p class="mb-3 text-sm text-rose-300">{{ fun.error }}</p>
      <button
        @click="fun.load()"
        class="rounded-lg bg-accent px-3 py-1.5 text-sm font-medium text-ink-950"
      >
        Повторить
      </button>
    </div>

    <div v-else-if="day" class="space-y-3">
      <!-- Гороскоп выбранного дня -->
      <div class="rounded-lg border border-slate-700/50 bg-slate-800/30 p-3">
        <p class="mb-1 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Гороскоп дня
        </p>
        <template v-if="day.horoscope.sign">
          <p class="text-sm font-medium text-slate-100">
            {{ day.horoscope.sign.emoji }} {{ day.horoscope.sign.name_ru }}
          </p>
          <p class="mt-1 text-sm text-slate-300">{{ day.horoscope.text }}</p>
        </template>
        <p v-else class="text-sm text-slate-400">
          Укажите дату рождения в профиле — появятся гороскоп и «карта дня» для вашего знака.
        </p>
      </div>

      <!-- Установка дня -->
      <div class="rounded-lg border border-violet-500/30 bg-violet-950/20 p-3">
        <p class="mb-1 text-xs font-semibold uppercase tracking-wider text-violet-300">
          Установка дня
        </p>
        <p class="text-sm text-slate-200">{{ day.setup }}</p>
      </div>

      <!-- Таро: только после действия -->
      <div class="rounded-lg border border-slate-700/50 bg-slate-800/30 p-3">
        <p class="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Карта Таро
        </p>
        <button
          v-if="!day.tarot_day"
          :disabled="fun.drawing !== null"
          @click="fun.draw('tarot_day')"
          class="rounded-lg bg-accent px-3 py-1.5 text-sm font-medium text-ink-950 transition-colors hover:bg-accent/80 disabled:opacity-50"
        >
          Вытянуть карту дня 🃏
        </button>
        <div v-else class="space-y-2">
          <div class="flex items-center gap-3">
            <span class="text-3xl">{{ day.tarot_day.emoji }}</span>
            <div>
              <p class="text-sm font-medium text-slate-100">{{ day.tarot_day.name_ru }}</p>
              <p class="text-xs text-slate-400">{{ day.tarot_day.meaning }}</p>
            </div>
          </div>
          <div v-if="day.tarot_free" class="flex items-center gap-3 border-t border-slate-700/50 pt-2">
            <span class="text-2xl">{{ day.tarot_free.emoji }}</span>
            <div>
              <p class="text-sm text-slate-100">
                {{ day.tarot_free.name_ru }}
                <span class="text-[10px] text-slate-500">— свободная</span>
              </p>
              <p class="text-xs text-slate-400">{{ day.tarot_free.meaning }}</p>
            </div>
          </div>
          <button
            :disabled="fun.drawing !== null"
            @click="fun.draw('tarot_free')"
            class="rounded-lg bg-slate-700/60 px-3 py-1.5 text-xs font-medium text-slate-100 transition-colors hover:bg-slate-600/60 disabled:opacity-50"
          >
            {{ day.tarot_free ? 'Ещё одна свободная' : 'Свободный расклад 🎴' }}
          </button>
        </div>
      </div>

      <!-- Кубик: только после действия -->
      <div class="rounded-lg border border-slate-700/50 bg-slate-800/30 p-3">
        <p class="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Кубик
        </p>
        <div class="flex items-center gap-3">
          <span v-if="diceFace" class="text-4xl leading-none text-slate-100">{{ diceFace }}</span>
          <button
            :disabled="fun.drawing !== null"
            @click="fun.draw('dice')"
            class="rounded-lg bg-slate-700/60 px-3 py-1.5 text-sm font-medium text-slate-100 transition-colors hover:bg-slate-600/60 disabled:opacity-50"
          >
            {{ diceFace ? 'Бросить ещё' : 'Бросить кубик 🎲' }}
          </button>
        </div>
      </div>

      <p v-if="fun.error" class="text-xs text-rose-300">{{ fun.error }}</p>

      <p class="text-[11px] leading-relaxed text-slate-500">{{ day.disclaimer }}</p>
    </div>
  </TileShell>
</template>
