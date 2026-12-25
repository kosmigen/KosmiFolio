<script setup lang="ts">
import {
  CAlert, CBadge, CCard, CCardBody, CSpinner, CTable, CTableBody, CTableDataCell,
  CTableHead, CTableHeaderCell, CTableRow,
} from '@coreui/vue'
import { onMounted, ref, shallowRef } from 'vue'
import { periodLabels } from '../api/analyses'
import { getHistory, type HistoryEntry } from '../api/research'

const history = shallowRef<HistoryEntry[]>([])
const loading = ref(true)
const error = ref('')
const displayDate = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium', timeStyle: 'short' })

function destination(kind: HistoryEntry['kind'], id: string) {
  return kind === 'screening'
    ? { name: 'screening', query: { screening: id } }
    : { name: 'compare', query: { analysis: id } }
}

function parentKind(item: HistoryEntry) {
  return item.kind === 'screening' || item.source_screening_id === item.parent_id ? 'screening' : 'comparison'
}

onMounted(async () => {
  try {
    history.value = await getHistory()
  } catch (cause) {
    error.value = cause instanceof Error ? cause.message : '无法加载分析记录。'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <h1 class="h3 mb-4">分析记录</h1>
  <CAlert v-if="error" color="danger">{{ error }}</CAlert>
  <CCard v-else>
    <CCardBody>
      <CSpinner v-if="loading" size="sm" aria-label="加载分析记录" />
      <div v-else-if="!history.length" class="d-flex align-items-center justify-content-between gap-2">
        <span class="text-body-secondary">暂无记录</span>
        <RouterLink class="btn btn-outline-primary btn-sm" :to="{ name: 'compare' }">基金对比</RouterLink>
      </div>
      <CTable v-else align="middle" class="mb-0 border" hover responsive>
        <CTableHead class="text-nowrap">
          <CTableRow>
            <CTableHeaderCell v-for="title in ['类型', '分析内容', '区间 / 截至', '数据来源', '来源记录', '保存时间']" :key="title"
              scope="col" class="bg-body-secondary">{{ title }}</CTableHeaderCell>
          </CTableRow>
        </CTableHead>
        <CTableBody class="text-nowrap">
          <CTableRow v-for="item in history" :key="item.id">
            <CTableDataCell>{{ item.kind === 'screening' ? '筛选' : '对比' }}</CTableDataCell>
            <CTableHeaderCell scope="row" class="codes">
              <RouterLink :to="destination(item.kind, item.id)">
                {{ item.kind === 'comparison' ? item.conditions.fund_codes.join(' · ') : `${item.candidate_count} 只候选 · ${item.selected_count} 只入选` }}
              </RouterLink>
            </CTableHeaderCell>
            <CTableDataCell>
              {{ periodLabels[item.conditions.period] }} · {{ item.kind === 'screening' ? item.requested_end : item.effective_end }}
            </CTableDataCell>
            <CTableDataCell>
              <CBadge :color="item.conditions.mode === 'demo' ? 'secondary' : 'success'">
                {{ item.conditions.mode === 'demo' ? '示例数据' : '公开净值' }}
              </CBadge>
            </CTableDataCell>
            <CTableDataCell>
              <RouterLink v-if="item.parent_id" :to="destination(parentKind(item), item.parent_id)">
                {{ parentKind(item) === 'screening' ? '原筛选' : '原对比' }}
              </RouterLink>
              <span v-else>—</span>
            </CTableDataCell>
            <CTableDataCell><time :datetime="item.created_at">{{ displayDate.format(new Date(item.created_at)) }}</time></CTableDataCell>
          </CTableRow>
        </CTableBody>
      </CTable>
    </CCardBody>
  </CCard>
</template>

<style scoped>
.codes a { display: block; width: fit-content; min-width: 9rem; max-width: min(44vw, 30rem); white-space: normal; }
</style>
