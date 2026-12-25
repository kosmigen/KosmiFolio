import { periodLabels, type AnalysisResult } from '../api/analyses'
import type { ScreeningResult } from '../api/research'

interface ReportRow {
  code: string
  name: string
  change: number | null
  drawdown: number | null
}

interface Report {
  title: string
  dates: string
  demo: boolean
  notes: string[]
  rows: ReportRow[]
  more: number
}

export type ChatMessage =
  | { role: 'user'; text: string }
  | { role: 'assistant'; text: string; error?: boolean; report?: Report }

// Keep only the figures returned for that turn, not all of the underlying NAV series.
export function reportFor(snapshot: AnalysisResult | ScreeningResult): Report {
  const screening = 'coverage_tolerance_days' in snapshot
  const items = screening ? snapshot.funds.filter(item => item.status === 'selected') : snapshot.funds
  const period = periodLabels[snapshot.conditions.period]
  const notes: string[] = []
  if (screening) {
    const missing = snapshot.funds.filter(item => item.status === 'insufficient').length
    if (missing) notes.push(missing + ' 只数据不足')
    if (snapshot.funds.some(item => item.stale)) notes.push('含过期缓存')
  } else {
    notes.push(...snapshot.warnings)
  }
  return {
    title: period + (screening ? ' · 入选 ' + items.length + ' / ' + snapshot.funds.length : ' · ' + items.length + ' 只基金'),
    dates: screening ? snapshot.requested_start + ' – ' + snapshot.requested_end
      : snapshot.effective_start + ' – ' + snapshot.effective_end,
    demo: snapshot.conditions.mode === 'demo',
    notes,
    rows: (screening ? items.slice(0, 5) : items).map(fund => ({
      name: fund.fund_name, code: fund.fund_code, change: fund.nav_change_pct, drawdown: fund.max_drawdown_pct,
    })),
    more: screening ? Math.max(0, items.length - 5) : 0,
  }
}

export function percentage(value: number | null) {
  if (value === null) return '—'
  return (value > 0 ? '+' : '') + value.toFixed(2) + '%'
}
