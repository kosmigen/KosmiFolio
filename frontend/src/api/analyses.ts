export type Period = '3m' | '6m' | '1y' | '3y'
export type ComparisonPeriod = Period | 'all' | `${number}m`
export type PeriodChoice = Period | 'all' | 'custom'
export type DataMode = 'live' | 'demo'

export interface AnalysisConditions {
  /** One or more distinct codes, ordered as selected. */
  fund_codes: string[]
  period: ComparisonPeriod
  mode: DataMode
  as_of?: string | null
}

export interface FundAnalysis {
  fund_code: string
  fund_name: string
  nav_change_pct: number
  max_drawdown_pct: number
  latest_nav: number
  values: number[]
  source: string
  fetched_at: string
  latest_available_date: string
  excluded_dates_count: number | null
  stale: boolean | null
}

export interface AnalysisResult {
  schema_version: number
  source_screening_id: string | null
  id: string | null
  parent_id: string | null
  created_at: string | null
  conditions: AnalysisConditions
  requested_start: string
  requested_end: string
  effective_start: string
  effective_end: string
  dates: string[]
  funds: FundAnalysis[]
  warnings: string[]
}

export interface AnalysisSummary {
  kind: 'comparison'
  parent_id: string | null
  source_screening_id: string | null
  id: string
  created_at: string
  conditions: AnalysisConditions
  effective_end: string
}

export const periodLabels: Record<Period, string> = {
  '3m': '近三个月', '6m': '近六个月', '1y': '近一年', '3y': '近三年',
}

export const comparisonLabels = { ...periodLabels, all: '成立以来' }

export function periodChoice(period: ComparisonPeriod): PeriodChoice {
  return period in comparisonLabels ? period as keyof typeof comparisonLabels : 'custom'
}

export function periodLabel(period: ComparisonPeriod): string {
  const choice = periodChoice(period)
  return choice === 'custom' ? `近 ${period.slice(0, -1)} 个月` : comparisonLabels[choice]
}

export const demoCodes = ['990901', '990902', '990903']

export async function request<T>(path: string, data?: object, method = data ? 'POST' : 'GET'): Promise<T> {
  const response = await fetch('/api' + path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  const body = await response.json().catch(() => null)
  if (!response.ok || body === null) {
    const detail = body?.detail
    if (typeof detail === 'string') throw new Error(detail)
    if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') {
      throw new Error(detail[0].msg.replace(/^Value error, /, ''))
    }
    throw new Error('请求失败，请重试。')
  }
  return body as T
}

export const getExample = () => request<AnalysisResult>('/examples/comparison')
export const getAnalysis = (id: string) => request<AnalysisResult>('/analyses/' + encodeURIComponent(id))
export const getHealth = () => request<{ model_enabled: boolean }>('/health')
export const runAnalysis = (conditions: AnalysisConditions) => request<AnalysisResult>('/analyses', conditions)
export const followUp = (message: string, conditions: AnalysisConditions, previousId?: string | null) => request<{
  message: string
  analysis: AnalysisResult
}>('/analyses/chat', {
  message,
  previous_id: previousId,
  conditions,
})
