const MONTHS_NOM = ['Январь','Февраль','Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь']
const MONTHS_GEN = ['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря']

export const WEEKDAYS = ['Пн','Вт','Ср','Чт','Пт','Сб','Вс']

export function toIso(d: Date): string {
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}
export function fromIso(iso: string): Date { return new Date(`${iso}T00:00:00`) }
export function addDays(iso: string, n: number): string {
  const d = fromIso(iso); d.setDate(d.getDate() + n); return toIso(d)
}
export function monthKey(iso: string): string { return iso.slice(0, 7) }
export function monthStart(key: string): string { return `${key}-01` }
export function monthEnd(key: string): string {
  const [y, m] = key.split('-').map(Number)
  return toIso(new Date(y, m, 0))
}
export function shiftMonth(key: string, delta: number): string {
  const [y, m] = key.split('-').map(Number)
  return toIso(new Date(y, m - 1 + delta, 1)).slice(0, 7)
}
export function monthLabel(key: string): string {
  const [y, m] = key.split('-').map(Number)
  return `${MONTHS_NOM[m - 1]} ${y}`
}
export function dayLabel(iso: string): string {
  const d = fromIso(iso)
  return `${d.getDate()} ${MONTHS_GEN[d.getMonth()]}`
}
export function weekdayIndex(iso: string): number { return (fromIso(iso).getDay() + 6) % 7 }
export function minIso(...v: string[]): string { return v.reduce((a, b) => (a < b ? a : b)) }
export function maxIso(...v: string[]): string { return v.reduce((a, b) => (a > b ? a : b)) }