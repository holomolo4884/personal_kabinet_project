<script setup lang="ts">
import { ref, watch } from 'vue'
import { useSessionStore } from '../stores/session'
import TileShell from './TileShell.vue'

const store = useSessionStore()
const birth = ref(store.profile?.birth_date ?? '')
const name = ref(store.profile?.display_name ?? '')

watch(() => store.profile?.birth_date, (v) => { birth.value = v ?? '' })

async function save() {
  await store.saveProfile({ birth_date: birth.value, display_name: name.value })
}
</script>

<template>
  <TileShell title="Профиль" :span="4">
    <div class="space-y-3">
      <label class="block">
        <span class="mb-1 block text-xs text-slate-400">Имя</span>
        <input v-model="name" maxlength="60"
          class="w-full rounded-lg border border-white/10 bg-ink-900 px-3 py-2 text-sm outline-none focus:border-accent" />
      </label>

      <label class="block">
        <span class="mb-1 block text-xs text-slate-400">Дата рождения</span>
        <input v-model="birth" type="date" :max="store.profile?.today"
          class="w-full rounded-lg border bg-ink-900 px-3 py-2 text-sm outline-none focus:border-accent"
          :class="store.fieldError?.field === 'birth_date' ? 'border-rose-500' : 'border-white/10'" />
      </label>

      <p v-if="store.fieldError?.field === 'birth_date'" class="text-xs text-rose-400" role="alert">
        {{ store.fieldError.message }}
      </p>

      <button :disabled="store.busy" @click="save"
        class="w-full rounded-lg bg-accent px-3 py-2 text-sm font-medium text-ink-950 transition hover:bg-accent-soft disabled:opacity-50">
        {{ store.busy ? 'Сохраняем…' : 'Сохранить' }}
      </button>

      <div v-if="store.profile && store.profile.age !== null" class="grid grid-cols-2 gap-2 pt-2">
        <div class="rounded-lg bg-ink-900 p-3">
          <div class="text-2xl font-semibold">{{ store.profile?.age }}</div>
          <div class="text-xs text-slate-400">полных лет</div>
        </div>
        <div class="rounded-lg bg-ink-900 p-3">
          <div class="text-2xl">{{ store.profile?.zodiac?.emoji }}</div>
          <div class="text-xs text-slate-400">{{ store.profile?.zodiac?.name_ru }}</div>
        </div>
      </div>
      <p v-else class="rounded-lg bg-ink-900 p-3 text-xs text-slate-400">
        Укажите дату рождения — рассчитаем возраст и знак зодиака.
      </p>

      <p v-if="store.profile?.zodiac" class="text-[11px] leading-snug text-slate-500">
        Знак зодиака — развлекательный элемент ({{ store.profile.zodiac.period_ru }}).
      </p>
    </div>
  </TileShell>
</template>