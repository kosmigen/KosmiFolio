import { request, type AnalysisResult, type AnalysisSummary, type DataMode, type Period } from './analyses'

export interface FundChoice {
  code: string
  name: string
}

export interface WatchlistItem {
  code: string
  name: string
  mode: DataMode
  note: string
  added_at: string
  status: 'available' | 'expired' | 'unavailable'
  latest_available_date: string | null
  fetched_at: string | null
  source: string | null
  error: string | null
}

export interface ScreeningConditions {
  mode: DataMode
  period: Period
  as_of: string | null
  max_drawdown_limit_pct: number | null
  min_nav_change_pct: number | null
  sort_by: 'nav_change_pct' | 'max_drawdown_pct'
  top_n: number | null
}

export interface ScreeningFund {
  fund_code: string
  fund_name: string
  status: 'selected' | 'rejected' | 'insufficient'
  reasons: string[]
  rank: number | null
  dates: string[]
  nav_change_pct: number | null
  max_drawdown_pct: number | null
  source: string | null
  fetched_at: string | null
  latest_available_date: string | null
  stale: boolean
}

export interface ScreeningResult {
  schema_version: number
  method_version: number
  id: string
  parent_id: string | null
  created_at: string
  conditions: ScreeningConditions
  requested_start: string
  requested_end: string
  coverage_tolerance_days: number
  funds: ScreeningFund[]
}

interface ScreeningSummary {
  kind: 'screening'
  id: string
  parent_id: string | null
  created_at: string
  conditions: ScreeningConditions
  requested_end: string
  candidate_count: number
  selected_count: number
}

export type HistoryEntry = AnalysisSummary | ScreeningSummary

export const getHistory = () => request<HistoryEntry[]>('/history')
export const getRecentFunds = () => request<FundChoice[]>('/funds/recent')
export const searchFunds = (query: string) => request<FundChoice[]>('/funds/search?q=' + encodeURIComponent(query))
export const getWatchlist = () => request<WatchlistItem[]>('/watchlist')
export const addFund = (code: string, note: string) => request<WatchlistItem>('/watchlist', { code, note })
export const removeFund = (code: string) => request<{ code: string }>('/watchlist/' + encodeURIComponent(code), undefined, 'DELETE')
export const runScreening = (conditions: ScreeningConditions) => request<ScreeningResult>('/screenings', conditions)
export const getScreening = (id: string) => request<ScreeningResult>('/screenings/' + encodeURIComponent(id))
export type PendingThreshold = 'max_drawdown_limit_pct' | 'min_nav_change_pct' | null
export const screenByChat = (
  message: string, conditions: ScreeningConditions, pending_threshold: PendingThreshold, previous_id?: string,
) => request<{
  message: string
  screening: ScreeningResult | null
  pending_threshold: PendingThreshold
  pending_conditions: ScreeningConditions | null
}>('/screenings/chat', { message, conditions, pending_threshold, previous_id })
export const compareScreened = (id: string, fund_codes: string[]) =>
  request<AnalysisResult>('/screenings/' + encodeURIComponent(id) + '/compare', { fund_codes })
