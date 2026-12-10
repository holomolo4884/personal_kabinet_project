export const COLOR_KEYS = ['emerald', 'sky', 'violet', 'amber', 'rose', 'teal'] as const

export const COLOR_DOT: Record<string, string> = {
  emerald: 'bg-emerald-400',
  sky: 'bg-sky-400',
  violet: 'bg-violet-400',
  amber: 'bg-amber-500',
  rose: 'bg-rose-400',
  teal: 'bg-teal-400',
}

export const COLOR_RING: Record<string, string> = {
  emerald: 'ring-emerald-400/60',
  sky: 'ring-sky-400/60',
  violet: 'ring-violet-400/60',
  amber: 'ring-amber-500/60',
  rose: 'ring-rose-400/60',
  teal: 'ring-teal-400/60',
}

export const HEAT_LEVELS = [
  'bg-zinc-800/60',
  'bg-amber-950/70',
  'bg-amber-800/70',
  'bg-amber-600/80',
  'bg-amber-500',
]

export function heatClass(scheduled: number, done: number, future: boolean): string {
  if (future) return 'bg-zinc-800/20 border border-zinc-700/30'
  if (!scheduled) return done ? HEAT_LEVELS[1] : HEAT_LEVELS[0]
  const r = done / scheduled
  if (r === 0) return HEAT_LEVELS[0]
  if (r < 0.34) return HEAT_LEVELS[1]
  if (r < 0.67) return HEAT_LEVELS[2]
  if (r < 1) return HEAT_LEVELS[3]
  return HEAT_LEVELS[4]
}
