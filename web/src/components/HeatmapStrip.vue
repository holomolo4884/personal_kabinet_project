<script setup lang="ts">
import { computed } from 'vue'
import { heatClass } from '../lib/colors'
import { dayLabel, weekdayIndex } from '../lib/dates'
import type { HistoryCell } from '../types'

const props = defineProps<{ cells: HistoryCell[]; today: string }>()

const heat = computed(() => {
  const past = props.cells.filter((c) => c.day <= props.today)
  const last = past.slice(-120)
  const pad = last.length ? weekdayIndex(last[0].day) : 0
  return { pad, items: last }
})
</script>

<template>
  <div>
    <div class="mb-2 flex items-baseline justify-between">
      <span class="text-xs text-slate-400">Последние 120 дней</span>
      <span class="text-[10px] text-slate-500">меньше → больше</span>
    </div>
    <div class="grid grid-flow-col grid-rows-7 gap-[3px] overflow-x-auto pb-1">
      <div v-for="n in heat.pad" :key="`pad-${n}`" class="h-3 w-3" />
      <div
        v-for="c in heat.items"
        :key="c.day"
        :title="`${dayLabel(c.day)}: ${c.done} из ${c.scheduled}`"
        class="h-3 w-3 rounded-[3px] transition-colors"
        :class="heatClass(c.scheduled, c.done, c.future)"
      />
    </div>
  </div>
</template>