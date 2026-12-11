<script setup lang="ts">
import {
  CAlert, CBadge, CCard, CCardBody, CCardFooter, CCardHeader, CCol, CRow, CSpinner,
  CTable, CTableBody, CTableDataCell, CTableHead, CTableHeaderCell, CTableRow,
} from '@coreui/vue'
import { defineAsyncComponent, onMounted, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  followUp, getAnalysis, getExample, getHealth, periodLabels, runAnalysis,
  type AnalysisResult, type Period,
} from '../api/analyses'
import AnalysisFilters from '../components/AnalysisFilters.vue'
import ChatPanel from '../components/ChatPanel.vue'

const ComparisonChart = defineAsyncComponent(() => import('../components/ComparisonChart.vue'))
const route = useRoute()
const router = useRouter()
const codes = ref('005827，110011')
const period = ref<Period>('1y')
const result = shallowRef<AnalysisResult>()
const pending = ref(false)
const modelEnabled = ref(false)
const error = ref('')
const messages = ref<{ role: 'user' | 'assistant'; text: string }[]>([])
const demoCodes = ['990901', '990902', '990903']

function describeError(cause: unknown) {
  return cause instanceof Error ? cause.message : '请求失败，请重试。'
}

function showResult(analysis: AnalysisResult, syncForm = true) {
  result.value = analysis
  if (syncForm) {
    codes.value = analysis.conditions.fund_codes.join('，')
    period.value = analysis.conditions.period
  }
}

async function showSaved(analysis: AnalysisResult) {
  if (route.name !== 'compare') return
  showResult(analysis)
  if (analysis.id) {
    await router.replace({ name: 'compare', query: { analysis: analysis.id } })
  }
}

async function submitComparison(demo = false) {
  const fundCodes = demo ? demoCodes.slice(0, 2) : codes.value.trim().split(/[，,、\s]+/).filter(Boolean)
  if (!fundCodes.length || fundCodes.length > 5 || fundCodes.some((code) => !/^\d{6}$/.test(code))) {
    error.value = '请输入 1 至 5 个六位基金代码，用逗号或空格分隔。'
    return
  }
  if (new Set(fundCodes).size !== fundCodes.length) {
    error.value = '每只基金只需输入一次。'
    return
  }

  pending.value = true
  error.value = ''
  try {
    const analysis = await runAnalysis({
      fund_codes: fundCodes,
      period: demo ? '1y' : period.value,
      mode: fundCodes.every((code) => demoCodes.includes(code)) ? 'demo' : 'live',
    })
    messages.value = []
    await showSaved(analysis)
  } catch (cause) {
    error.value = describeError(cause)
  } finally {
    pending.value = false
  }
}

async function submitFollowup(message: string) {
  if (!result.value || pending.value) return
  pending.value = true
  error.value = ''
  messages.value.push({ role: 'user', text: message })
  try {
    const reply = await followUp(message, result.value)
    await showSaved(reply.analysis)
    messages.value.push({ role: 'assistant', text: reply.message })
  } catch (cause) {
    messages.value.push({ role: 'assistant', text: describeError(cause) })
  } finally {
    pending.value = false
  }
}

function percentage(value: number) {
  return (value > 0 ? '+' : '') + value.toFixed(2) + '%'
}

watch(() => route.query.analysis, async (id, _previous, onCleanup) => {
  if (route.name !== 'compare' || (typeof id === 'string' && id === result.value?.id)) return
  let current = true
  onCleanup(() => { current = false })
  pending.value = true
  error.value = ''
  try {
    const analysis = typeof id === 'string' ? await getAnalysis(id) : await getExample()
    if (current) {
      messages.value = []
      showResult(analysis, typeof id === 'string')
    }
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
  <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
    <div>
      <h1 class="h3 mb-1">基金对比</h1>
      <p class="text-body-secondary mb-0">比较共同日期内的单位净值变化与回撤。</p>
    </div>
    <div v-if="result" class="d-flex flex-wrap align-items-center gap-2 small">
      <CBadge :color="result.conditions.mode === 'demo' ? 'secondary' : 'success'">
        {{ result.conditions.mode === 'demo' ? '示例数据' : '公开净值' }}
      </CBadge>
      <span class="text-body-secondary">数据截止 <time :datetime="result.effective_end">{{ result.effective_end }}</time></span>
    </div>
  </div>

  <AnalysisFilters v-model:codes="codes" v-model:period="period" :busy="pending" @analyze="submitComparison()" @demo="submitComparison(true)" />
  <CAlert v-if="error" color="danger" class="mt-4">{{ error }}</CAlert>

  <CRow class="g-4 mt-0">
    <CCol :xs="12" :xl="8" :aria-busy="pending">
      <template v-if="result">
        <CCard class="mb-4">
          <CCardBody>
            <CRow class="align-items-start g-2 mb-3">
              <CCol>
                <h2 class="h5 card-title mb-0">单位净值变化</h2>
                <div class="small text-body-secondary">
                  {{ result.effective_start }} 至 {{ result.effective_end }} · {{ result.dates.length }} 个共同净值日
                </div>
              </CCol>
              <CCol xs="auto">
                <CBadge color="primary">{{ periodLabels[result.conditions.period] }}</CBadge>
              </CCol>
            </CRow>
            <ComparisonChart :analysis="result" />
          </CCardBody>
          <CCardFooter class="small text-body-secondary">
            以共同起始日为基准计算单位净值变化，未计入现金分红。
          </CCardFooter>
        </CCard>
        <CCard>
          <CCardHeader><h2 class="h6 mb-0">指标对比</h2></CCardHeader>
          <CCardBody>
            <CTable align="middle" class="mb-0 border" hover responsive>
              <CTableHead class="text-nowrap">
                <CTableRow>
                  <CTableHeaderCell scope="col" class="bg-body-secondary">基金</CTableHeaderCell>
                  <CTableHeaderCell scope="col" class="bg-body-secondary text-end">区间变化</CTableHeaderCell>
                  <CTableHeaderCell scope="col" class="bg-body-secondary text-end">最大回撤</CTableHeaderCell>
                  <CTableHeaderCell scope="col" class="bg-body-secondary text-end">期末单位净值</CTableHeaderCell>
                </CTableRow>
              </CTableHead>
              <CTableBody class="text-nowrap">
                <CTableRow v-for="fund in result.funds" :key="fund.fund_code">
                  <CTableHeaderCell scope="row">
                    {{ fund.fund_name }}
                    <small v-if="fund.fund_name !== fund.fund_code" class="text-body-secondary ms-1">{{ fund.fund_code }}</small>
                  </CTableHeaderCell>
                  <CTableDataCell class="text-end" :class="{ 'text-success': fund.nav_change_pct > 0, 'text-danger': fund.nav_change_pct < 0 }">
                    {{ percentage(fund.nav_change_pct) }}
                  </CTableDataCell>
                  <CTableDataCell class="text-end text-danger">{{ percentage(fund.max_drawdown_pct) }}</CTableDataCell>
                  <CTableDataCell class="text-end">{{ fund.latest_nav.toFixed(4) }}</CTableDataCell>
                </CTableRow>
              </CTableBody>
            </CTable>
            <CAlert v-for="warning in result.warnings" :key="warning" color="warning" class="mt-3 mb-0">{{ warning }}</CAlert>
            <details class="small text-body-secondary mt-3">
              <summary>数据来源与区间</summary>
              <p class="mt-2 mb-1">申请区间 {{ result.requested_start }} 至 {{ result.requested_end }}</p>
              <ul class="mb-0"><li v-for="fund in result.funds" :key="fund.fund_code">
                {{ fund.fund_name }} · {{ fund.source }} · 最新可用净值日 {{ fund.latest_available_date }}
              </li></ul>
            </details>
          </CCardBody>
        </CCard>
      </template>
      <CCard v-else>
        <CCardBody class="text-body-secondary" aria-live="polite">
          <CSpinner v-if="pending" size="sm" class="me-2" aria-hidden="true" />
          {{ pending ? '正在加载比较结果…' : '输入基金代码后运行对比。' }}
        </CCardBody>
      </CCard>
    </CCol>
    <CCol :xs="12" :xl="4">
      <ChatPanel :available="!!result" :busy="pending" :model-enabled="modelEnabled" :messages="messages" @submit="submitFollowup" />
    </CCol>
  </CRow>
</template>
