<script setup lang="ts">
import { CButton, CCard, CCardBody, CFormInput, CFormLabel, CFormSelect, CSpinner } from '@coreui/vue'
import { ref } from 'vue'
import { comparisonLabels, type PeriodChoice } from '../api/analyses'
import type { FundChoice } from '../api/research'
import FundPicker from './FundPicker.vue'

defineProps<{ busy: boolean; hasResult: boolean; demo: boolean; validPeriod: boolean }>()
const funds = defineModel<FundChoice[]>('funds', { required: true })
const asOf = defineModel<string>('asOf', { required: true })
const period = defineModel<PeriodChoice>('period', { required: true })
const months = defineModel<number | string>('months', { required: true })
const emit = defineEmits<{ analyze: []; preview: []; restart: [] }>()
const picker = ref<InstanceType<typeof FundPicker>>()
defineExpose({ hide: () => picker.value?.hide(), show: () => picker.value?.show() })
</script>

<template>
  <CCard>
    <CCardBody>
      <FundPicker ref="picker" v-model="funds" :busy="busy" :has-result="hasResult" :demo="demo"
        @preview="emit('preview')" @restart="emit('restart')" />
      <form class="criteria" :class="{ custom: period === 'custom' }" @submit.prevent="emit('analyze')">
        <div>
          <CFormLabel for="comparison-period">区间</CFormLabel>
          <CFormSelect id="comparison-period" v-model="period" :disabled="busy">
            <option v-for="(label, value) in comparisonLabels" :key="value" :value="value">{{ label }}</option>
            <option value="custom">自定义</option>
          </CFormSelect>
        </div>
        <div v-if="period === 'custom'">
          <CFormLabel for="comparison-months">月数</CFormLabel>
          <input id="comparison-months" v-model="months" type="number" class="form-control"
            min="1" step="1" required inputmode="numeric" :disabled="busy" />
        </div>
        <div>
          <CFormLabel for="as-of">截止日</CFormLabel>
          <CFormInput id="as-of" v-model="asOf" type="date" :disabled="busy" />
        </div>
        <CButton type="submit" color="primary" :disabled="busy || !funds.length || !validPeriod">
          <CSpinner v-if="busy" size="sm" aria-hidden="true" />对比
        </CButton>
      </form>
    </CCardBody>
  </CCard>
</template>

<style scoped>
.card { container-type: inline-size; }
.criteria { margin-top: 1.15rem; padding-top: 1rem; border-top: 1px solid var(--cui-border-color); display: grid; grid-template-columns: minmax(7.4rem, 1fr) minmax(9.25rem, 1.25fr) minmax(5.35rem, .85fr); gap: .75rem; align-items: end; }
.criteria label { font-size: .85rem; color: #4e5a72; margin-bottom: .4rem; }
.criteria :is(input, select, button) { min-width: 0; min-height: 2.65rem; border-radius: .5rem; }
.criteria input { max-width: 100%; }
.criteria.custom { grid-template-columns: 1fr minmax(5rem, .7fr) minmax(9.25rem, 1.3fr) minmax(5rem, .8fr); }
@container (max-width: 33rem) {
  .criteria.custom { grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); }
  .criteria.custom button { grid-column: auto; }
}
@container (max-width: 26rem) {
  .criteria { grid-template-columns: minmax(0, 1fr) minmax(0, 1.35fr); gap: .625rem; }
  .criteria :is(select, input) { font-size: .9rem; padding-left: .45rem; }
  .criteria select { padding-right: 1.4rem; background-position: right .4rem center; }
  .criteria button { grid-column: 1 / -1; }
  .criteria.custom { grid-template-columns: minmax(0, 1.5fr) minmax(0, 1fr); }
}
</style>
