<script setup lang="ts">
import {
  CAlert, CBadge, CButton, CCard, CCardBody, CCol, CFormInput, CFormLabel, CFormSelect, CRow, CSpinner,
} from '@coreui/vue'
import { computed, onMounted, reactive, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getHealth, periodLabels, type DataMode, type Period } from '../api/analyses'
import {
  compareScreened, getScreening, getWatchlist, runScreening, screenByChat,
  type PendingThreshold, type ScreeningConditions, type ScreeningResult,
} from '../api/research'
import ChatPanel from '../components/ChatPanel.vue'
import { reportFor, type ChatMessage } from '../components/chat'
import ScreeningResults from '../components/ScreeningResults.vue'

const route = useRoute()
const router = useRouter()
const result = shallowRef<ScreeningResult>()
const modelEnabled = ref(false)
const pendingThreshold = ref<PendingThreshold>(null)
const messages = ref<ChatMessage[]>([])
const error = ref('')
const pending = ref(false)
const counts = ref<Record<DataMode, number>>({ demo: 0, live: 0 })
const loading = ref(true)
const form = reactive({
  mode: 'live' as DataMode, period: '1y' as Period, asOf: '', limit: '', minimum: '', top: '',
  sort: 'nav_change_pct' as ScreeningConditions['sort_by'],
})
const conditions = computed<ScreeningConditions>(() => ({
  mode: form.mode, period: form.period, as_of: form.asOf || null,
  max_drawdown_limit_pct: form.limit === '' ? null : Number(form.limit),
  min_nav_change_pct: form.minimum === '' ? null : Number(form.minimum),
  sort_by: form.sort, top_n: form.top === '' ? null : Number(form.top),
}))
const busy = computed(() => loading.value || pending.value)
const available = computed(() => counts.value[form.mode] > 0)
const draft = computed(() => result.value && Object.entries(conditions.value).some(
  ([key, value]) => result.value?.conditions[key as keyof ScreeningConditions] !== value,
))

function show(snapshot: ScreeningResult) {
  result.value = snapshot
  fillConditions(snapshot.conditions)
}

function fillConditions(c: ScreeningConditions) {
  Object.assign(form, {
    mode: c.mode, period: c.period, asOf: c.as_of ?? '', limit: String(c.max_drawdown_limit_pct ?? ''),
    minimum: String(c.min_nav_change_pct ?? ''), top: String(c.top_n ?? ''), sort: c.sort_by,
  })
}

function describe(cause: unknown) {
  return cause instanceof Error ? cause.message : '请求失败，请重试。'
}

async function submit(message?: string) {
  if (busy.value || !available.value) return
  pending.value = true
  error.value = ''
  try {
    let snapshot: ScreeningResult | null
    if (message) {
      messages.value.push({ role: 'user', text: message })
      const reply = await screenByChat(message, conditions.value, pendingThreshold.value, draft.value ? undefined : result.value?.id)
      pendingThreshold.value = reply.pending_threshold
      if (reply.pending_conditions) fillConditions(reply.pending_conditions)
      snapshot = reply.screening
      messages.value.push({ role: 'assistant', text: reply.message, report: snapshot ? reportFor(snapshot) : undefined })
    } else {
      snapshot = await runScreening(conditions.value)
      pendingThreshold.value = null
      messages.value = []
    }
    if (!snapshot || route.name !== 'screening') return
    show(snapshot)
    await router.replace({ name: 'screening', query: { screening: snapshot.id } })
  } catch (cause) {
    if (message) messages.value.push({ role: 'assistant', text: describe(cause), error: true })
    else error.value = describe(cause)
  } finally {
    pending.value = false
  }
}

async function compare(codes: string[]) {
  if (!result.value || pending.value) return
  pending.value = true
  error.value = ''
  try {
    const comparison = await compareScreened(result.value.id, codes)
    if (route.name === 'screening') await router.push({ name: 'compare', query: { analysis: comparison.id } })
  } catch (cause) {
    error.value = describe(cause)
  } finally {
    pending.value = false
  }
}

watch(() => route.query.screening, async (id, _previous, cleanup) => {
  if (route.name !== 'screening' || (typeof id === 'string' && id === result.value?.id)) return
  let active = true
  cleanup(() => { active = false })
  error.value = ''
  result.value = undefined
  pendingThreshold.value = null
  messages.value = []
  pending.value = typeof id === 'string'
  if (typeof id !== 'string') return
  try {
    const snapshot = await getScreening(id)
    if (active) show(snapshot)
  } catch (cause) {
    if (active) error.value = describe(cause)
  } finally {
    if (active) pending.value = false
  }
}, { immediate: true })

onMounted(async () => {
  void getHealth().then((health) => { modelEnabled.value = health.model_enabled }).catch(() => {})
  try {
    const items = await getWatchlist()
    for (const item of items) counts.value[item.mode]++
    if (!route.query.screening && !counts.value.live && counts.value.demo) form.mode = 'demo'
  } catch (cause) {
    error.value = describe(cause)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="research-space">
    <section class="research-form screening">
      <CCard>
        <CCardBody>
          <div class="d-flex align-items-center justify-content-between mb-3">
            <h2 class="h5 mb-0">筛选条件</h2>
            <RouterLink class="small text-decoration-none" :to="{ name: 'watchlist' }">{{ !loading && !available ? '添加自选' : '自选基金池' }}</RouterLink>
          </div>
          <form @submit.prevent="submit()">
            <CRow class="g-3 align-items-end">
              <CCol :xs="12" :sm="4">
                <CFormLabel for="scope">候选范围</CFormLabel>
                <CFormSelect id="scope" v-model="form.mode" :disabled="busy">
                  <option value="live">公开基金（{{ counts.live }}）</option>
                  <option value="demo">合成示例（{{ counts.demo }}）</option>
                </CFormSelect>
              </CCol>
              <CCol :xs="12" :sm="4">
                <CFormLabel for="period">筛选区间</CFormLabel>
                <CFormSelect id="period" v-model="form.period" :disabled="busy">
                  <option v-for="(label, value) in periodLabels" :key="value" :value="value">{{ label }}</option>
                </CFormSelect>
              </CCol>
              <CCol :xs="12" :sm="4">
                <CFormLabel for="cutoff">截止日</CFormLabel>
                <CFormInput id="cutoff" v-model="form.asOf" type="date" :disabled="busy" />
              </CCol>
              <CCol :xs="12" :sm="6">
                <CFormLabel for="drawdown">最大回撤幅度上限（%）</CFormLabel>
                <CFormInput id="drawdown" v-model="form.limit" type="number" min="0" max="100" step="any" :disabled="busy" />
              </CCol>
              <CCol :xs="12" :sm="6">
                <CFormLabel for="minimum">区间变化下限（%）</CFormLabel>
                <CFormInput id="minimum" v-model="form.minimum" type="number" min="-100" step="any" :disabled="busy" />
              </CCol>
              <CCol :xs="12" :sm="6">
                <CFormLabel for="sort">排序方式</CFormLabel>
                <CFormSelect id="sort" v-model="form.sort" :disabled="busy">
                  <option value="nav_change_pct">区间变化降序</option>
                  <option value="max_drawdown_pct">回撤幅度升序</option>
                </CFormSelect>
              </CCol>
              <CCol>
                <CFormLabel for="top">入选上限（只）</CFormLabel>
                <CFormInput id="top" v-model="form.top" type="number" min="1" step="1" :disabled="busy" />
              </CCol>
              <CCol xs="auto">
                <CButton type="submit" color="primary" :disabled="busy || !available">
                  <CSpinner v-if="busy" size="sm" aria-hidden="true" class="me-1" />运行筛选
                </CButton>
              </CCol>
            </CRow>
            <CBadge v-if="draft" color="warning" class="mt-2 text-dark" role="status">条件未应用</CBadge>
          </form>
        </CCardBody>
      </CCard>
      <CAlert v-if="error" color="danger" class="mt-3 mb-0">{{ error }}</CAlert>
    </section>
    <ChatPanel screening :busy="busy" :available="available" :result="result" :model-enabled="modelEnabled" :messages="messages" @submit="submit" />
    <div v-if="result" class="research-results">
      <ScreeningResults :key="result.id" :result="result" :busy="busy" @compare="compare" />
    </div>
  </div>
</template>

<style scoped>
.screening { container-type: inline-size; }
@container (max-width: 34rem) {
  .screening :deep(.form-select), .screening :deep(.form-control), .screening :deep(.form-label) { font-size: .875rem; }
  .screening :deep(.form-select) { padding-right: 1.5rem; background-position: right .375rem center; }
  .screening :deep(.col-sm-4:first-child) { width: 100%; }
  .screening :deep(.col-sm-4:not(:first-child)) { width: 50%; }
}
</style>
