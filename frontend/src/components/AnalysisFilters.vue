<script setup lang="ts">
import { CButton, CCard, CCardBody, CCol, CFormInput, CFormLabel, CFormSelect, CRow } from '@coreui/vue'
import { periodLabels, type Period } from '../api/analyses'

defineProps<{ busy: boolean }>()
const codes = defineModel<string>('codes', { required: true })
const period = defineModel<Period>('period', { required: true })
const emit = defineEmits<{ analyze: []; demo: [] }>()
</script>

<template>
  <CCard>
    <CCardBody>
      <form @submit.prevent="emit('analyze')">
        <CRow class="align-items-end g-3">
          <CCol :xs="12" :sm="6" :xl="6">
            <CFormLabel for="fund-codes">基金代码</CFormLabel>
            <CFormInput id="fund-codes" v-model="codes" placeholder="如 005827，110011" autocomplete="off" :disabled="busy" />
          </CCol>
          <CCol :xs="12" :sm="6" :xl="2">
            <CFormLabel for="comparison-period">比较区间</CFormLabel>
            <CFormSelect id="comparison-period" v-model="period" :disabled="busy">
              <option v-for="(label, value) in periodLabels" :key="value" :value="value">{{ label }}</option>
            </CFormSelect>
          </CCol>
          <CCol :xs="12" :xl="4" class="d-flex flex-wrap gap-2">
            <CButton type="submit" color="primary" :disabled="busy">{{ busy ? '分析中…' : '运行对比' }}</CButton>
            <CButton type="button" color="secondary" variant="outline" :disabled="busy" @click="emit('demo')">查看示例</CButton>
          </CCol>
        </CRow>
      </form>
    </CCardBody>
  </CCard>
</template>
