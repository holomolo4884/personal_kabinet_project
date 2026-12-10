<script setup lang="ts">
defineProps<{ value: number }>()

function shouldShowDot(value: number, pos: number): boolean {
  const dots: Record<number, number[]> = {
    1: [5],
    2: [1, 9],
    3: [1, 5, 9],
    4: [1, 3, 7, 9],
    5: [1, 3, 5, 7, 9],
    6: [1, 3, 4, 6, 7, 9]
  }
  return dots[value]?.includes(pos) ?? false
}
</script>

<template>
  <div class="relative w-16 h-16 bg-white rounded-xl shadow-lg border border-white/5 flex items-center justify-center">
    <div class="grid grid-cols-3 gap-1.5 p-3 w-full h-full">
      <div v-for="i in 9" :key="i" class="w-3 h-3 rounded-full" 
           :class="{ 'bg-slate-900': shouldShowDot(value, i) }"></div>
    </div>
  </div>
</template>
