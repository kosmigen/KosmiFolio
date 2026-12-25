<script setup lang="ts">
import { CAlert, CBadge, CCard, CCardBody, CSpinner } from '@coreui/vue'
import { computed, defineAsyncComponent, onMounted, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  demoCodes, followUp, getAnalysis, getExample, getHealth, periodChoice, periodLabel, runAnalysis,
  type AnalysisConditions, type AnalysisResult, type PeriodChoice,
} from '../api/analyses'
import type { FundChoice } from '../api/research'
import AnalysisFilters from '../components/AnalysisFilters.vue'
import ChatPanel from '../components/ChatPanel.vue'
import { reportFor, type ChatMessage } from '../components/chat'

const ComparisonChart = defineAsyncComponent(() => import('../components/ComparisonChart.vue'))
const route = useRoute()
const router = useRouter()
const filters = ref<InstanceType<typeof AnalysisFilters>>()
const funds = ref<FundChoice[]>([])
const asOf = ref('')
const period = ref<PeriodChoice>('1y')
const months = ref<number | string>('')
const result = shallowRef<AnalysisResult>()
const pending = ref(false)
const modelEnabled = ref(false)
const error = ref('')
const messages = ref<ChatMessage[]>([])
const demo = computed(() => funds.value.length ? demoCodes.includes(funds.value[0].code) : result.value?.conditions.mode === 'demo')
const validPeriod = computed(() => period.value !== 'custom' || /^[1-9][0-9]{0,5}$/.test(String(months.value)))
const form = computed<AnalysisConditions>(() => ({
  fund_codes: funds.value.map(fund => fund.code),
  period: period.value === 'custom' ? `${Number(months.value)}m` : period.value,
  as_of: asOf.value || null,
  mode: demo.value ? 'demo' : 'live',
}))
const draft = computed(() => {
  const conditions = result.value?.conditions
  return conditions && (form.value.fund_codes.join() !== conditions.fund_codes.join()
    || form.value.period !== conditions.period || asOf.value !== (conditions.as_of ?? ''))
})
const displayTime = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })

watch(form, () => { error.value = '' })

function describeError(cause: unknown) {
  return cause instanceof Error ? cause.message : '请求失败，请重试。'
}

function reset() {
  filters.value?.hide()
  funds.value = []
  period.value = '1y'
  months.value = ''
  asOf.value = ''
  error.value = ''
  messages.value = []
  result.value = undefined
}

function restart() {
  if (route.query.analysis) void router.replace({ name: 'compare' })
  else reset()
}

function showResult(analysis: AnalysisResult, syncForm = true) {
  result.value = analysis
  if (syncForm) {
    filters.value?.hide()
    funds.value = analysis.funds.map(fund => ({ code: fund.fund_code, name: fund.fund_name }))
    const value = analysis.conditions.period
    period.value = periodChoice(value)
    if (period.value === 'custom') months.value = Number(value.slice(0, -1))
    asOf.value = analysis.conditions.as_of ?? ''
  }
}

async function submit(action: 'compare' | 'preview' | 'chat', message = '') {
  if (pending.value) return
  const current = action === 'chat' ? result.value : undefined
  const conditions = current?.conditions ?? form.value
  if (action !== 'preview' && !conditions.fund_codes.length) return
  if (action !== 'preview' && !current && !validPeriod.value) {
    error.value = '请输入有效的正整数月数。'
    return
  }
  pending.value = true
  error.value = ''
  if (message) messages.value.push({ role: 'user', text: message })
  try {
    let analysis: AnalysisResult
    if (action === 'preview') {
      analysis = await getExample()
    } else if (action === 'chat') {
      const reply = await followUp(message, conditions, current?.id)
      analysis = reply.analysis
      messages.value.push({ role: 'assistant', text: reply.message, report: reportFor(analysis) })
    } else {
      analysis = await runAnalysis(conditions)
    }
    if (!message) messages.value = []
    if (route.name !== 'compare') return
    showResult(analysis, !current || !draft.value)
    if (analysis.id) await router.replace({ name: 'compare', query: { analysis: analysis.id } })
  } catch (cause) {
    if (message) messages.value.push({ role: 'assistant', text: describeError(cause), error: true })
    else error.value = describeError(cause)
  } finally {
    pending.value = false
  }
}

watch(() => route.query.analysis, async (id, _previous, onCleanup) => {
  if (route.name !== 'compare' || (typeof id === 'string' && id === result.value?.id)) return
  reset()
  pending.value = typeof id === 'string'
  if (typeof id !== 'string') return
  let current = true
  onCleanup(() => { current = false })
  try {
    const analysis = await getAnalysis(id)
    if (current) showResult(analysis)
  } catch (cause) {
    if (current) error.value = describeError(cause)
  } finally {
    if (current) pending.value = false
  }
}, { immediate: true })

onMounted(() => {
  void getHealth().then((health) => { modelEnabled.value = health.model_enabled }).catch(() => {})
})
</script>

<template>
  <div class="research-space">
    <section class="research-form">
      <AnalysisFilters ref="filters" v-model:funds="funds" v-model:as-of="asOf" v-model:period="period"
        v-model:months="months" :valid-period="validPeriod" :busy="pending" :has-result="!!result" :demo="demo"
        @analyze="submit('compare')" @preview="submit('preview')" @restart="restart" />
      <CAlert v-if="error" color="danger" class="mt-3 mb-0">{{ error }}</CAlert>
    </section>
    <ChatPanel :available="!!result || !!funds.length" :result="result" :selection="funds"
      :busy="pending" :draft="draft" :model-enabled="modelEnabled" :messages="messages"
      @select-funds="filters?.show()" @submit="submit('chat', $event)" />
    <section v-if="result || pending" class="research-results" :aria-busy="pending">
      <CCard v-if="result">
        <CCardBody>
          <ComparisonChart :analysis="result">
            <h2 class="h5 mb-0">单位净值变化</h2>
            <CBadge v-if="result.conditions.mode === 'demo'" color="secondary">{{ result.id ? '示例数据' : '示例预览' }}</CBadge>
            <CBadge v-if="draft" color="warning" class="text-dark" role="status">条件未应用</CBadge>
            <RouterLink v-if="result.source_screening_id" class="small"
              :to="{ name: 'screening', query: { screening: result.source_screening_id } }">原筛选</RouterLink>
            <span class="small text-body-secondary ms-sm-auto">{{ result.effective_start }} – {{ result.effective_end }}</span>
            <template #warnings>
              <CAlert v-for="warning in result.warnings" :key="warning" color="warning" class="mt-3 mb-0">{{ warning }}</CAlert>
            </template>
          </ComparisonChart>
          <details class="small text-body-secondary mt-3">
            <summary>数据来源</summary>
            <div class="my-2">
              {{ periodLabel(result.conditions.period) }} · 申请区间 {{ result.requested_start }} 至 {{ result.requested_end }}
              · {{ result.dates.length }} 个共同净值日 · 不含现金分红
            </div>
            <ul class="mb-0 ps-3">
              <li v-for="fund in result.funds" :key="fund.fund_code" class="mb-2">
                {{ fund.fund_code }} · {{ fund.source }} · 最新可用净值日 {{ fund.latest_available_date }}
                <br />取数时间 <time :datetime="fund.fetched_at">{{ displayTime.format(new Date(fund.fetched_at)) }}</time>
                <strong v-if="fund.stale">（过期缓存）</strong> ·
                {{ fund.excluded_dates_count == null ? '旧记录未统计排除日期' : '申请区间内排除 ' + fund.excluded_dates_count + ' 个有效净值日' }}
              </li>
            </ul>
          </details>
        </CCardBody>
      </CCard>
      <CSpinner v-else size="sm" aria-label="加载对比结果" />
    </section>
  </div>
</template>
