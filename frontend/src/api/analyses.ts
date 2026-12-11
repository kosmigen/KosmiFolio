export type Period = '3m' | '6m' | '1y' | '3y'
export type DataMode = 'live' | 'demo'

export interface AnalysisConditions {
  fund_codes: string[]
  period: Period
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
}

export interface AnalysisResult {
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
  id: string
  created_at: string
  conditions: AnalysisConditions
  effective_end: string
}

export const periodLabels: Record<Period, string> = {
  '3m': '近三个月', '6m': '近六个月', '1y': '近一年', '3y': '近三年',
}

async function request<T>(path: string, data?: object): Promise<T> {
  const response = await fetch('/api' + path, data ? {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  } : undefined)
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
export const getHistory = () => request<AnalysisSummary[]>('/analyses')
export const getAnalysis = (id: string) => request<AnalysisResult>('/analyses/' + encodeURIComponent(id))
export const getHealth = () => request<{ model_enabled: boolean }>('/health')
export const runAnalysis = (conditions: AnalysisConditions) => request<AnalysisResult>('/analyses', conditions)
export const followUp = (message: string, analysis: AnalysisResult) => request<{
  message: string
  analysis: AnalysisResult
}>('/analyses/chat', {
  message,
  previous_id: analysis.id,
  conditions: analysis.conditions,
})
