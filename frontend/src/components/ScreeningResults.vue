<script setup lang="ts">
import {
  CBadge, CButton, CCard, CCardBody, CCardHeader, CFormCheck, CTable, CTableBody,
  CTableDataCell, CTableHead, CTableHeaderCell, CTableRow,
} from '@coreui/vue'
import { computed, ref } from 'vue'
import { periodLabels } from '../api/analyses'
import type { ScreeningFund, ScreeningResult } from '../api/research'

const props = defineProps<{ result: ScreeningResult; busy: boolean }>()
const emit = defineEmits<{ compare: [codes: string[]] }>()
const selected = ref<string[]>([])
const groupLabels = { selected: '入选', rejected: '未达标', insufficient: '数据不足' }
const groups = computed(() => (Object.keys(groupLabels) as ScreeningFund['status'][]).map((status) => ({
  status, label: groupLabels[status], funds: props.result.funds.filter((fund) => fund.status === status),
})))
const criteria = computed(() => {
  const { period, max_drawdown_limit_pct: limit, min_nav_change_pct: minimum, sort_by, top_n } = props.result.conditions
  return [
    periodLabels[period],
    limit == null ? null : `回撤幅度 ≤ ${limit}%`,
    minimum == null ? null : `区间变化 ≥ ${minimum}%`,
    sort_by === 'nav_change_pct' ? '区间变化降序' : '回撤幅度升序',
    top_n == null ? null : `前 ${top_n} 只`,
  ].filter(Boolean).join(' · ')
})
const displayTime = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })
</script>

<template>
  <CCard>
    <CCardHeader class="d-flex flex-wrap align-items-center justify-content-between gap-2 py-3">
      <div class="d-flex gap-2 align-items-center">
        <h2 class="h5 mb-0">筛选结果</h2>
        <CBadge :color="result.conditions.mode === 'demo' ? 'secondary' : 'success'">
          {{ result.conditions.mode === 'demo' ? '示例数据' : '公开净值' }}
        </CBadge>
      </div>
      <CButton color="primary" size="sm" :disabled="busy || !selected.length" @click="emit('compare', selected)">
        对比已选（{{ selected.length }}）
      </CButton>
    </CCardHeader>
    <CCardBody>
      <div>{{ result.requested_start }} 至 {{ result.requested_end }} · 共 {{ result.funds.length }} 只 · {{ criteria }}</div>
      <section v-for="group in groups" :key="group.status" class="mt-4">
        <h3 class="h6">{{ group.label }} <span class="text-body-secondary ms-1">{{ group.funds.length }}</span></h3>
        <CTable v-if="group.funds.length" responsive hover align="middle" class="mb-0 border">
          <CTableHead class="text-nowrap">
            <CTableRow>
              <CTableHeaderCell scope="col" class="bg-body-secondary">选择</CTableHeaderCell>
              <CTableHeaderCell scope="col" class="bg-body-secondary">基金 / 达标排名</CTableHeaderCell>
              <CTableHeaderCell scope="col" class="bg-body-secondary text-end">区间变化</CTableHeaderCell>
              <CTableHeaderCell scope="col" class="bg-body-secondary text-end">最大回撤</CTableHeaderCell>
              <CTableHeaderCell scope="col" class="bg-body-secondary">判定依据</CTableHeaderCell>
            </CTableRow>
          </CTableHead>
          <CTableBody>
            <CTableRow v-for="fund in group.funds" :key="fund.fund_code">
              <CTableDataCell>
                <CFormCheck v-model="selected" :value="fund.fund_code" :aria-label="'选择 ' + fund.fund_code"
                  :disabled="busy" />
              </CTableDataCell>
              <CTableHeaderCell scope="row">
                {{ fund.fund_name }}
                <small class="d-block text-body-secondary fw-normal text-nowrap">
                  {{ fund.fund_name !== fund.fund_code ? fund.fund_code : '' }}
                  {{ fund.rank ? '第 ' + fund.rank + ' 名' : '' }}
                </small>
                <CBadge v-if="fund.stale" color="warning" class="text-dark">过期缓存</CBadge>
              </CTableHeaderCell>
              <CTableDataCell class="text-end text-nowrap">{{ fund.nav_change_pct == null ? '—' : fund.nav_change_pct + '%' }}</CTableDataCell>
              <CTableDataCell class="text-end text-nowrap">{{ fund.max_drawdown_pct == null ? '—' : fund.max_drawdown_pct + '%' }}</CTableDataCell>
              <CTableDataCell class="small evidence">
                <div v-for="reason in fund.reasons" :key="reason">{{ reason }}</div>
                <details v-if="fund.source" class="text-body-secondary mt-1">
                  <summary>{{ fund.dates.length }} 个净值日<span v-if="fund.dates.length"> · {{ fund.dates[0] }} 至 {{ fund.dates.at(-1) }}</span></summary>
                  {{ fund.source }} · 最新净值日 {{ fund.latest_available_date }}
                  <div v-if="fund.fetched_at">取数时间 {{ displayTime.format(new Date(fund.fetched_at)) }}</div>
                  <div v-if="fund.dates.length" class="observations mt-2">{{ fund.dates.join('、') }}</div>
                </details>
              </CTableDataCell>
            </CTableRow>
          </CTableBody>
        </CTable>
      </section>
      <details class="small text-body-secondary mt-3">
        <summary>筛选口径</summary>
        <div class="mt-2">
          v{{ result.method_version }} · 各自净值日 · 不含现金分红 · 有效净值日 ≥ 2 · 首尾缺口各 ≤ {{ result.coverage_tolerance_days }} 天
        </div>
      </details>
    </CCardBody>
  </CCard>
</template>

<style scoped>
.evidence { min-width: 15rem; }
.observations { max-height: 7rem; overflow: auto; }
table { font-variant-numeric: tabular-nums; }
@container (max-width: 44rem) {
  table, tbody { display: block; }
  tr { display: grid; grid-template-columns: 2rem minmax(0, 1fr) repeat(2, minmax(5.5rem, auto)); align-items: center; }
  th, td { border: 0; padding: .65rem .35rem; font-size: .875rem; }
  thead { display: block; }
  thead th:first-child, thead th:last-child { position: absolute; clip-path: inset(50%); }
  thead th:nth-child(2) { grid-column: 1 / 3; }
  tbody tr + tr { border-top: 1px solid var(--cui-border-color); }
  tbody th { overflow-wrap: anywhere; }
  tbody small { white-space: normal !important; }
  .evidence { grid-column: 1 / -1; min-width: 0; padding: 0 .65rem .75rem; overflow-wrap: anywhere; }
}
@container (max-width: 24rem) {
  tr { grid-template-columns: 1.75rem 1fr 1fr; }
  thead { position: absolute; clip-path: inset(50%); width: 1px; overflow: hidden; }
  tbody th { grid-column: 2 / -1; }
  tbody td:nth-child(3) { grid-column: 1 / 3; text-align: left !important; }
  tbody td:nth-child(3), tbody td:nth-child(4) { padding-top: 0; }
  tbody td:nth-child(3)::before, tbody td:nth-child(4)::before { display: block; font-size: .8rem; color: var(--cui-secondary-color); }
  tbody td:nth-child(3)::before { content: "区间变化"; }
  tbody td:nth-child(4)::before { content: "最大回撤"; }
}
</style>
