export interface Zodiac { key: string; name_ru: string; emoji: string; period_ru: string }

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

export interface Tile { id: string; title: string; visible: boolean; span: number }
export interface Interest { tag: string; label: string; emoji: string; priority: number; delta: number; effective: number }
export interface Params { values: Record<string, number>; ranges: Record<string, [number, number, number, string]> }
export interface Source { id: string; name: string; lang: string; tags: string[]; enabled: boolean; last_status: string; last_error: string | null; last_fetch_at: string | null }
export interface Meta { app_name: string; version: string; news_mode: string; schema_version: string; disclaimers: Record<string, string>; demo: boolean }
export interface Bootstrap { profile: Profile; interests: Interest[]; params: Params; sources: Source[]; meta: Meta }
export interface ApiErrorDetail { code: string; message: string; field: string | null }