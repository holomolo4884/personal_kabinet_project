export interface Zodiac {
  key: string
  name_ru: string
  emoji: string
  period_ru: string
}

export interface Profile {
  display_name: string
  birth_date: string | null
  age: number | null
  zodiac: Zodiac | null
  days_until_birthday: number | null
  timezone: string
  news_lang: string
  selected_date: string
  today: string
  tiles: Tile[]
}

export interface Tile {
  id: string
  title: string
  visible: boolean
  span: number
}

export interface Interest {
  tag: string
  label: string
  emoji: string
  priority: number
  delta: number
  effective: number
}

export interface Params {
  values: Record<string, number>
  ranges: Record<string, [number, number, number, string]>
}

export interface Source {
  id: string
  name: string
  lang: string
  tags: string[]
  enabled: boolean
  last_status: string
  last_error: string | null
  last_fetch_at: string | null
}

export interface Meta {
  app_name: string
  version: string
  news_mode: string
  schema_version: string
  disclaimers: Record<string, string>
  demo: boolean
}

export interface Bootstrap {
  profile: Profile
  interests: Interest[]
  params: Params
  sources: Source[]
  meta: Meta
}

export interface ApiErrorDetail {
  code: string
  message: string
  field: string | null
}

export interface DayCell {
  day: string
  scheduled: boolean
  done: boolean
  future: boolean
}

export interface HabitDay {
  id: number
  title: string
  emoji: string
  color: string
  weekdays: number[]
  schedule_label: string
  scheduled: boolean
  done: boolean
  streak: number
  best_streak: number
  completed_30: number
  scheduled_30: number
  rate_30: number
  recent: DayCell[]
}

export interface DaySummary {
  scheduled: number
  done: number
  rate: number
}

export interface Day {
  selected_date: string
  today: string
  is_future: boolean
  habits: HabitDay[]
  summary: DaySummary
}

export interface HistoryCell {
  day: string
  scheduled: number
  done: number
  future: boolean
}

export interface HabitStats {
  id: number
  title: string
  emoji: string
  color: string
  completed: number
  scheduled: number
  rate: number
  best_streak: number
}

export interface History {
  date_from: string
  date_to: string
  today: string
  cells: HistoryCell[]
  habits: HabitStats[]
}

export interface HabitCreatePayload {
  title: string
  emoji: string
  color: string
  weekdays: number[]
}

export interface Article {
  id: number
  title: string
  summary: string
  url: string
  source_id: string
  published_at: string
  tags: string[]
  score: number
  reasons: string[]
}

export interface NewsResponse {
  articles: Article[]
  interests_used: string[]
}

export interface TarotCard {
  index: number
  key: string
  name_ru: string
  emoji: string
  meaning: string
}

export interface Horoscope {
  sign: Zodiac | null
  text: string
}

export interface FunDay {
  day: string
  is_future: boolean
  horoscope: Horoscope
  setup: string
  tarot_day: TarotCard | null
  tarot_free: TarotCard | null
  dice_face: number | null
  disclaimer: string
}

export type FunKind = 'tarot_day' | 'tarot_free' | 'dice'
