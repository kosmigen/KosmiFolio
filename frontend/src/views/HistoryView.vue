<script setup lang="ts">
import {
  CAlert, CBadge, CCard, CCardBody, CSpinner, CTable, CTableBody, CTableDataCell,
  CTableHead, CTableHeaderCell, CTableRow,
} from '@coreui/vue'
import { onMounted, ref, shallowRef } from 'vue'
import { getHistory, periodLabels, type AnalysisSummary } from '../api/analyses'

const history = shallowRef<AnalysisSummary[]>([])
const loading = ref(true)
const error = ref('')
const displayDate = new Intl.DateTimeFormat('zh-CN', { dateStyle: 'medium' })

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
  <div class="mb-4">
    <h1 class="h3 mb-1">分析记录</h1>
    <p class="text-body-secondary mb-0">打开已保存的分析，查看当时的条件和图表。</p>
  </div>
  <CAlert v-if="error" color="danger">{{ error }}</CAlert>
  <CCard v-else>
    <CCardBody>
      <p v-if="loading" class="text-body-secondary mb-0" role="status">
        <CSpinner size="sm" class="me-2" aria-hidden="true" />正在加载分析记录…
      </p>
      <p v-else-if="!history.length" class="text-body-secondary mb-0">
        还没有分析记录。<RouterLink :to="{ name: 'compare' }">去运行一次对比</RouterLink>
      </p>
      <CTable v-else align="middle" class="mb-0 border" hover responsive>
        <CTableHead class="text-nowrap">
          <CTableRow>
            <CTableHeaderCell scope="col" class="bg-body-secondary">基金代码</CTableHeaderCell>
            <CTableHeaderCell scope="col" class="bg-body-secondary">比较区间</CTableHeaderCell>
            <CTableHeaderCell scope="col" class="bg-body-secondary">数据来源</CTableHeaderCell>
            <CTableHeaderCell scope="col" class="bg-body-secondary">保存日期</CTableHeaderCell>
          </CTableRow>
        </CTableHead>
        <CTableBody class="text-nowrap">
          <CTableRow v-for="item in history" :key="item.id">
            <CTableHeaderCell scope="row">
              <RouterLink :to="{ name: 'compare', query: { analysis: item.id } }">{{ item.conditions.fund_codes.join(' · ') }}</RouterLink>
            </CTableHeaderCell>
            <CTableDataCell>{{ periodLabels[item.conditions.period] }}</CTableDataCell>
            <CTableDataCell>
              <CBadge :color="item.conditions.mode === 'demo' ? 'secondary' : 'success'">
                {{ item.conditions.mode === 'demo' ? '示例数据' : '公开净值' }}
              </CBadge>
            </CTableDataCell>
            <CTableDataCell><time :datetime="item.created_at">{{ displayDate.format(new Date(item.created_at)) }}</time></CTableDataCell>
          </CTableRow>
        </CTableBody>
      </CTable>
    </CCardBody>
  </CCard>
</template>
