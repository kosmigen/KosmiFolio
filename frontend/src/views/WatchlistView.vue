<script setup lang="ts">
import {
  CAlert, CBadge, CButton, CCard, CCardBody, CCardHeader, CCol, CFormCheck, CFormInput,
  CFormLabel, CRow, CSpinner, CTable, CTableBody, CTableDataCell, CTableHead, CTableHeaderCell, CTableRow,
} from '@coreui/vue'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { demoCodes, runAnalysis } from '../api/analyses'
import { addFund, getWatchlist, removeFund, type WatchlistItem } from '../api/research'

const router = useRouter()
const items = ref<WatchlistItem[]>([])
const selected = ref<string[]>([])
const code = ref('')
const note = ref('')
const error = ref('')
const loading = ref(true)
const pending = ref(false)
const mode = computed(() => demoCodes.includes(selected.value[0]) ? 'demo' : 'live')
const statusLabels = { available: '可用', expired: '缓存已过期', unavailable: '暂无净值' }
const displayTime = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })

async function perform(task: () => Promise<void>) {
  if (pending.value) return
  pending.value = true
  error.value = ''
  try {
    await task()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '操作失败，请重试。'
  } finally {
    pending.value = false
    loading.value = false
  }
}

onMounted(() => perform(async () => { items.value = await getWatchlist() }))

function add() {
  if (!/^\d{6}$/.test(code.value.trim())) {
    error.value = '基金代码须为六位数字。'
    return
  }
  void perform(async () => {
    const item = await addFund(code.value.trim(), note.value.trim())
    items.value.unshift(item)
    code.value = note.value = ''
  })
}

function remove(item: WatchlistItem) {
  if (!window.confirm(`移除自选基金 ${item.code}${item.note ? ' 及其备注' : ''}？`)) return
  void perform(async () => {
    await removeFund(item.code)
    items.value = items.value.filter((row) => row.code !== item.code)
    selected.value = selected.value.filter((value) => value !== item.code)
  })
}

function compare() {
  void perform(async () => {
    const result = await runAnalysis({ fund_codes: selected.value, period: '1y', mode: mode.value })
    await router.push({ name: 'compare', query: { analysis: result.id } })
  })
}
</script>

<template>
  <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-4">
    <h1 class="h3 mb-0">自选基金池</h1>
    <RouterLink class="btn btn-outline-primary" :to="{ name: 'screening' }">条件筛选</RouterLink>
  </div>
  <CCard class="mb-4">
    <CCardBody>
      <form @submit.prevent="add">
        <CRow class="align-items-end g-3">
          <CCol :xs="12" :md="4" :xl="3">
            <CFormLabel for="new-code">基金代码</CFormLabel>
            <CFormInput id="new-code" v-model="code" inputmode="numeric" autocomplete="off" :disabled="pending" />
          </CCol>
          <CCol>
            <CFormLabel for="new-note">备注</CFormLabel>
            <CFormInput id="new-note" v-model="note" maxlength="300" :disabled="pending" />
          </CCol>
          <CCol xs="auto">
            <CButton color="primary" type="submit" :disabled="pending || !code.trim()">加入自选</CButton>
          </CCol>
        </CRow>
      </form>
    </CCardBody>
  </CCard>
  <CAlert v-if="error" color="danger">{{ error }}</CAlert>
  <CCard :aria-busy="pending">
    <CCardHeader class="d-flex flex-wrap align-items-center justify-content-between gap-2">
      <h2 class="h6 mb-0">我的基金 <span class="text-body-secondary ms-1">{{ items.length }}</span></h2>
      <div class="d-flex gap-3 align-items-center">
        <CSpinner v-if="pending" size="sm" aria-label="正在处理" />
        <span class="small text-body-secondary">已选 {{ selected.length }} 只</span>
        <CButton color="primary" size="sm" :disabled="pending || !selected.length" @click="compare">对比近一年</CButton>
      </div>
    </CCardHeader>
    <CCardBody v-if="!loading && items.length">
      <CTable responsive hover align="middle" class="mb-0 border">
        <CTableHead class="text-nowrap bg-body-secondary">
          <CTableRow>
            <CTableHeaderCell v-for="title in ['选择', '基金', '最新净值日', '取数状态', '备注', '操作']" :key="title" scope="col" class="bg-body-secondary">{{ title }}</CTableHeaderCell>
          </CTableRow>
        </CTableHead>
        <CTableBody>
          <CTableRow v-for="item in items" :key="item.code">
            <CTableDataCell>
              <CFormCheck v-model="selected" :value="item.code" :aria-label="'选择 ' + item.code"
                :disabled="pending || (selected.length > 0 && mode !== item.mode)" />
            </CTableDataCell>
            <CTableHeaderCell scope="row">
              <div class="text-nowrap">{{ item.name }}</div>
              <small class="text-body-secondary fw-normal">{{ item.name === item.code ? '名称暂缺' : item.code }} · {{ item.mode === 'demo' ? '示例' : '公开' }}</small>
            </CTableHeaderCell>
            <CTableDataCell class="text-nowrap">{{ item.latest_available_date ?? '—' }}</CTableDataCell>
            <CTableDataCell>
              <CBadge :color="item.status === 'available' ? 'success' : 'warning'" class="text-dark">{{ statusLabels[item.status] }}</CBadge>
              <small v-if="item.error" class="d-block text-body-secondary">{{ item.error }}</small>
              <small v-if="item.fetched_at" class="d-block text-body-secondary">{{ item.source }} · {{ displayTime.format(new Date(item.fetched_at)) }}</small>
            </CTableDataCell>
            <CTableDataCell class="text-break">{{ item.note || '—' }}</CTableDataCell>
            <CTableDataCell>
              <CButton size="sm" color="danger" variant="ghost" class="text-nowrap" :disabled="pending" @click="remove(item)">移除</CButton>
            </CTableDataCell>
          </CTableRow>
        </CTableBody>
      </CTable>
    </CCardBody>
  </CCard>
</template>
