<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useFunStore } from '../stores/fun'
import Dice from './Dice.vue'
import TileShell from './TileShell.vue'

const fun = useFunStore()

const day = computed(() => fun.data)

onMounted(() => {
  if (!fun.data) fun.load()
})
</script>

<template>
  <TileShell title="Развлечения" hint="развлекательный контент" :span="12">
    <div v-if="fun.loading && !day" class="space-y-3">
      <div v-for="n in 3" :key="n" class="h-16 animate-pulse rounded-lg bg-white/5" />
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

    <div v-else-if="day" class="space-y-4">
      <!-- Верхняя строка: Гороскоп и Установка дня в 2 колонки -->
      <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
        <!-- Гороскоп выбранного дня -->
        <div class="rounded-xl border border-amber-500/20 bg-gradient-to-br from-amber-950/20 via-zinc-900/40 to-zinc-900/50 p-4 shadow-sm relative overflow-hidden group">
          <div class="absolute -right-4 -top-4 w-16 h-16 bg-amber-500/5 rounded-full blur-2xl group-hover:bg-amber-500/10 transition-all"></div>
          <p class="mb-2 text-xs font-semibold uppercase tracking-wider text-amber-500 flex items-center gap-1.5">
            <span class="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse"></span>
            Гороскоп дня
          </p>
          <template v-if="day.horoscope.sign">
            <p class="text-sm font-medium text-white flex items-center gap-2">
              <span class="text-lg drop-shadow-md">{{ day.horoscope.sign.emoji }}</span>
              <span class="bg-clip-text text-transparent bg-gradient-to-r from-white to-amber-200">{{ day.horoscope.sign.name_ru }}</span>
            </p>
            <p class="mt-2 text-sm text-zinc-300 leading-relaxed">{{ day.horoscope.text }}</p>
          </template>
          <p v-else class="text-sm text-zinc-500 italic">
            Укажите дату рождения в профиле — появятся гороскоп и карта дня.
          </p>
        </div>

        <!-- Установка дня -->
        <div class="rounded-xl border border-amber-500/20 bg-gradient-to-br from-amber-900/20 via-zinc-900/40 to-zinc-900/50 p-4 shadow-sm relative overflow-hidden group">
          <div class="absolute -right-4 -top-4 w-16 h-16 bg-amber-500/5 rounded-full blur-2xl group-hover:bg-amber-500/10 transition-all"></div>
          <p class="mb-2 text-xs font-semibold uppercase tracking-wider text-amber-400 flex items-center gap-1.5">
            <span class="w-1.5 h-1.5 rounded-full bg-amber-400"></span>
            Фокус дня
          </p>
          <p class="text-sm text-zinc-200 leading-relaxed font-medium">{{ day.setup }}</p>
        </div>
      </div>

      <!-- Нижняя строка: Таро и Кубик в 2 колонки -->
      <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
        <!-- Карта Таро -->
        <div class="rounded-xl border border-white/5 bg-ink-900/50 p-4 flex flex-col justify-between">
          <div>
            <p class="mb-3 text-xs font-semibold uppercase tracking-wider text-zinc-400">
              🃏 Карта Таро
            </p>
            <button
              v-if="!day.tarot_day"
              :disabled="fun.drawing !== null"
              @click="fun.draw('tarot_day')"
              class="w-full rounded-lg bg-accent py-2.5 text-sm font-medium text-ink-950 transition-all hover-glow disabled:opacity-50"
            >
              Вытянуть карту дня 🃏
            </button>
            <div v-else class="space-y-3">
              <div class="flex items-center gap-3 rounded-lg bg-zinc-800/40 border border-white/5 p-3">
                <span class="text-4xl">{{ day.tarot_day.emoji }}</span>
                <div>
                  <p class="text-xs text-amber-500 font-medium">Карта дня</p>
                  <p class="text-sm font-semibold text-white">{{ day.tarot_day.name_ru }}</p>
                  <p class="text-xs text-zinc-400 mt-0.5">{{ day.tarot_day.meaning }}</p>
                </div>
              </div>
              
              <div v-if="day.tarot_free" class="flex items-center gap-3 rounded-lg bg-zinc-800/40 border border-white/5 p-3">
                <span class="text-3xl">{{ day.tarot_free.emoji }}</span>
                <div>
                  <p class="text-xs text-zinc-500 font-medium">Свободный расклад</p>
                  <p class="text-sm font-semibold text-white">{{ day.tarot_free.name_ru }}</p>
                  <p class="text-xs text-zinc-400 mt-0.5">{{ day.tarot_free.meaning }}</p>
                </div>
              </div>
            </div>
          </div>

          <div v-if="day.tarot_day" class="mt-4">
            <button
              :disabled="fun.drawing !== null"
              @click="fun.draw('tarot_free')"
              class="w-full rounded-lg border border-white/10 bg-zinc-800/50 py-2 text-xs font-medium text-zinc-200 transition-colors hover:bg-zinc-700/50 disabled:opacity-50"
            >
              {{ day.tarot_free ? '🔄 Вытянуть другую свободную карту' : 'Свободный расклад 🎴' }}
            </button>
          </div>
        </div>

        <!-- Кубик -->
        <div class="rounded-xl border border-white/5 bg-ink-900/50 p-4 flex flex-col justify-between">
          <div>
            <p class="mb-3 text-xs font-semibold uppercase tracking-wider text-zinc-400">
              🎲 Виртуальный кубик
            </p>
            <div class="flex items-center justify-center py-6 bg-zinc-800/20 border border-white/5 rounded-xl mb-4">
              <Dice v-if="day.dice_face" :value="day.dice_face" />
              <span v-else class="text-sm text-zinc-600 italic">Бросок еще не производился</span>
            </div>
          </div>
          <button
            :disabled="fun.drawing !== null"
            @click="fun.draw('dice')"
            class="w-full rounded-lg bg-accent hover:bg-accent-soft py-2.5 text-sm font-medium text-ink-950 transition-all hover-glow disabled:opacity-50"
          >
            {{ day.dice_face ? '🎲 Бросить ещё раз' : 'Бросить кубик 🎲' }}
          </button>
        </div>
      </div>

      <p v-if="fun.error" class="text-xs text-rose-400">{{ fun.error }}</p>

      <p class="text-[11px] leading-relaxed text-zinc-600 border-t border-white/5 pt-2">{{ day.disclaimer }}</p>
    </div>
  </TileShell>
</template>
