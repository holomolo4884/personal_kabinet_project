export const COLOR_KEYS = ['emerald', 'sky', 'violet', 'amber', 'rose', 'teal'] as const

export const COLOR_DOT: Record<string, string> = {
  emerald: 'bg-emerald-400',
  sky: 'bg-sky-400',
  violet: 'bg-violet-400',
  amber: 'bg-amber-400',
  rose: 'bg-rose-400',
  teal: 'bg-teal-400',
}

export const COLOR_RING: Record<string, string> = {
  emerald: 'ring-emerald-400/60',
  sky: 'ring-sky-400/60',
  violet: 'ring-violet-400/60',
  amber: 'ring-amber-400/60',
  rose: 'ring-rose-400/60',
  teal: 'ring-teal-400/60',
}

export const HEAT_LEVELS = [
  'bg-ink-900',
  'bg-emerald-900/70',
  'bg-emerald-700/70',
  'bg-emerald-500/80',
  'bg-emerald-400',
]

export function heatClass(scheduled: number, done: number, future: boolean): string {
  if (future) return 'bg-ink-900/40'
  if (!scheduled) return done ? HEAT_LEVELS[1] : HEAT_LEVELS[0]
  const r = done / scheduled
  if (r === 0) return HEAT_LEVELS[0]
  if (r < 0.34) return HEAT_LEVELS[1]
  if (r < 0.67) return HEAT_LEVELS[2]
  if (r < 1) return HEAT_LEVELS[3]
  return HEAT_LEVELS[4]
}