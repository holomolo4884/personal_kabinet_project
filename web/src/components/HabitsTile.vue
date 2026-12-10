<script setup lang="ts">
import { computed, ref } from 'vue'
import { COLOR_DOT, COLOR_KEYS, COLOR_RING } from '../lib/colors'
import { WEEKDAYS, dayLabel } from '../lib/dates'
import { useHabitsStore } from '../stores/habits'
import type { HabitDay } from '../types'
import TileShell from './TileShell.vue'

const habits = useHabitsStore()

const title = ref('')
const emoji = ref('✅')
const color = ref('emerald')
const weekdays = ref<number[]>([0, 1, 2, 3, 4, 5, 6])
const confirmId = ref<number | null>(null)

const presets = [
  { label: 'Ежедневно', days: [0, 1, 2, 3, 4, 5, 6] },
  { label: 'По будням', days: [0, 1, 2, 3, 4] },
  { label: 'По выходным', days: [5, 6] },
]

const canMark = computed(() => !(habits.day?.is_future ?? false))

function toggleWeekday(i: number) {
  weekdays.value = weekdays.value.includes(i)
    ? weekdays.value.filter((d) => d !== i)
    : [...weekdays.value, i].sort()
}

async function submit() {
  const ok = await habits.create({
    title: title.value,
    emoji: emoji.value,
    color: color.value,
    weekdays: weekdays.value,
  })
  if (ok) title.value = ''
}

function stripClass(cell: { scheduled: boolean; done: boolean; future: boolean }, h: HabitDay) {
  if (cell.future) return 'bg-ink-900/40'
  if (cell.done) return COLOR_DOT[h.color]
  return cell.scheduled ? 'bg-white/15' : 'bg-ink-900'
}
</script>

<template>
  <TileShell title="Привычки" hint="отметки за выбранный день" :span="12">
    <div class="grid gap-6 lg:grid-cols-3">
      <!-- Форма -->
      <div class="space-y-3 lg:col-span-1">
        <label class="block">
          <span class="mb-1 block text-xs text-slate-400">Новая привычка</span>
          <input
            v-model="title"
            placeholder="Например, зарядка"
            class="w-full rounded-lg border bg-ink-900 px-3 py-2 text-sm outline-none focus:border-accent"
            :class="habits.fieldError?.field === 'title' ? 'border-rose-500' : 'border-white/10'"
            @keyup.enter="submit"
          />
        </label>
        <p v-if="habits.fieldError" class="text-xs text-rose-400" role="alert">
          {{ habits.fieldError.message }}
        </p>

        <div class="flex items-center gap-2">
          <input
            v-model="emoji"
            maxlength="8"
            class="w-16 rounded-lg border border-white/10 bg-ink-900 px-2 py-2 text-center text-sm"
          />
          <div class="flex gap-1.5">
            <button
              v-for="c in COLOR_KEYS"
              :key="c"
              :class="[
                'h-6 w-6 rounded-full transition',
                COLOR_DOT[c],
                color === c ? `ring-2 ring-offset-2 ring-offset-ink-800 ${COLOR_RING[c]}` : 'opacity-60',
              ]"
              :aria-label="c"
              @click="color = c"
            />
          </div>
        </div>

        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="p in presets"
            :key="p.label"
            class="rounded-full border border-white/10 px-2.5 py-1 text-[11px] text-slate-400 hover:border-accent"
            @click="weekdays = [...p.days]"
          >
            {{ p.label }}
          </button>
        </div>

        <div class="grid grid-cols-7 gap-1">
          <button
            v-for="(w, i) in WEEKDAYS"
            :key="w"
            class="rounded-md py-1 text-[11px] transition"
            :class="weekdays.includes(i) ? 'bg-accent/25 text-accent-soft' : 'bg-ink-900 text-slate-500'"
            @click="toggleWeekday(i)"
          >
            {{ w }}
          </button>
        </div>

        <button
          :disabled="habits.creating"
          class="w-full rounded-lg bg-accent px-3 py-2 text-sm font-medium text-ink-950 hover:bg-accent-soft disabled:opacity-50"
          @click="submit"
        >
          {{ habits.creating ? 'Создаём…' : 'Добавить привычку' }}
        </button>
      </div>

      <!-- Список -->
      <div class="lg:col-span-2">
        <div v-if="habits.loadingDay && !habits.day" class="space-y-2">
          <div v-for="n in 3" :key="n" class="h-16 animate-pulse rounded-lg bg-ink-900" />
        </div>

        <div v-else-if="habits.error" class="rounded-lg border border-rose-500/40 p-4">
          <p class="text-sm text-rose-300">{{ habits.error }}</p>
        </div>

        <div
          v-else-if="!habits.day?.habits.length"
          class="rounded-lg border border-dashed border-white/15 p-6 text-center"
        >
          <p class="text-sm text-slate-300">Привычек пока нет</p>
          <p class="mt-1 text-xs text-slate-500">
            Создайте первую слева — отметки будут привязаны к выбранному дню.
          </p>
        </div>

        <template v-else>
          <p
            v-if="habits.day.is_future"
            class="mb-3 rounded-lg bg-amber-500/10 px-3 py-2 text-xs text-amber-200"
          >
            {{ dayLabel(habits.day.selected_date) }} — будущий день. Отметки недоступны, просмотр можно.
          </p>

          <ul class="space-y-2">
            <li
              v-for="h in [...habits.scheduledHabits, ...habits.bonusHabits]"
              :key="h.id"
              class="rounded-lg bg-ink-900 p-3"
              :class="h.scheduled ? '' : 'opacity-60'"
            >
              <div class="flex items-start gap-3">
                <button
                  :disabled="!canMark || habits.pending.includes(h.id)"
                  class="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-md border text-sm transition disabled:opacity-40"
                  :class="h.done ? `${COLOR_DOT[h.color]} border-transparent text-ink-950` : 'border-white/20'"
                  :aria-pressed="h.done"
                  @click="habits.toggle(h.id, !h.done)"
                >
                  <span v-if="h.done">✓</span>
                </button>

                <div class="min-w-0 flex-1">
                  <div class="flex flex-wrap items-baseline gap-2">
                    <span class="truncate text-sm font-medium">{{ h.emoji }} {{ h.title }}</span>
                    <span class="text-[11px] text-slate-500">{{ h.schedule_label }}</span>
                    <span v-if="!h.scheduled" class="text-[11px] text-slate-500">· не по расписанию</span>
                    <span v-if="h.streak > 0" class="text-[11px] text-amber-300">🔥 {{ h.streak }}</span>
                  </div>

                  <div class="mt-2 flex items-center gap-3">
                    <div class="flex gap-[3px]">
                      <span
                        v-for="c in h.recent"
                        :key="c.day"
                        :title="`${c.day}: ${c.done ? 'выполнено' : c.scheduled ? 'пропуск' : 'не по расписанию'}`"
                        class="h-2.5 w-2.5 rounded-[2px]"
                        :class="stripClass(c, h)"
                      />
                    </div>
                    <span class="text-[11px] tabular-nums text-slate-500">
                      {{ h.completed_30 }}/{{ h.scheduled_30 }} за 30 дней ·
                      рекорд {{ h.best_streak }}
                    </span>
                  </div>
                </div>

                <button
                  v-if="confirmId !== h.id"
                  class="shrink-0 text-xs text-slate-500 hover:text-rose-300"
                  @click="confirmId = h.id"
                >
                  Удалить
                </button>
                <div v-else class="shrink-0 text-right">
                  <p class="mb-1 text-[10px] text-rose-300">Вместе с историей?</p>
                  <button class="text-xs text-rose-300 underline" @click="habits.remove(h.id); confirmId = null">
                    Да
                  </button>
                  <button class="ml-2 text-xs text-slate-400" @click="confirmId = null">Нет</button>
                </div>
              </div>
            </li>
          </ul>
        </template>
      </div>
    </div>
  </TileShell>
</template>