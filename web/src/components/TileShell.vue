<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{ title: string; hint?: string; span?: number }>(), {
  span: 4,
})

const SPANS: Record<number, string> = {
  3: 'sm:col-span-3',
  4: 'sm:col-span-4',
  6: 'sm:col-span-6',
  8: 'sm:col-span-8',
  12: 'sm:col-span-12',
}
const spanClass = computed(() => SPANS[props.span] ?? 'sm:col-span-4')
</script>

<template>
  <section :class="['tile', 'col-span-1', spanClass]">
    <header class="mb-4 flex items-baseline justify-between gap-3">
      <h2 class="text-sm font-semibold uppercase tracking-wider text-slate-300">{{ title }}</h2>
      <span v-if="hint" class="text-xs text-slate-500">{{ hint }}</span>
    </header>
    <slot />
  </section>
</template>