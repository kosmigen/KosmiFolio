<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { init, use, type EChartsCoreOption, type EChartsType } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { AnalysisResult } from '../api/analyses'

use([LineChart, GridComponent, TooltipComponent, CanvasRenderer])

const props = defineProps<{ analysis: AnalysisResult }>()
const chartElement = ref<HTMLDivElement>()
const hidden = ref<string[]>([])
const colors = ref<string[]>([])
let chart: EChartsType | undefined
let observer: ResizeObserver | undefined

function draw() {
  if (!chart || !chartElement.value) return
  const style = getComputedStyle(chartElement.value)
  const coreui = (token: string) => style.getPropertyValue('--cui-' + token).trim()
  colors.value = ['primary', 'info', 'warning', 'danger', 'success'].map(coreui)
  const { dates, funds } = props.analysis
  const option: EChartsCoreOption = {
    color: colors.value,
    animationDuration: 280,
    grid: { top: 16, left: 55, right: 21, bottom: 34 },
    tooltip: {
      trigger: 'axis',
      renderMode: 'richText',
      confine: true,
      backgroundColor: coreui('body-bg'),
      borderColor: coreui('border-color'),
      textStyle: { color: coreui('body-color'), fontSize: 12 },
      valueFormatter: (value: unknown) => typeof value === 'number' ? value.toFixed(2) + '%' : '—',
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLine: { lineStyle: { color: coreui('border-color') } },
      axisTick: { show: false },
      axisLabel: { color: coreui('secondary-color'), hideOverlap: true, formatter: (value: string) => value.slice(0, 7) },
    },
    yAxis: {
      type: 'value',
      splitNumber: 5,
      axisLabel: { color: coreui('secondary-color'), formatter: '{value}%' },
      splitLine: { lineStyle: { color: coreui('border-color'), type: 'dashed' } },
    },
    series: funds.flatMap((fund, index) => hidden.value.includes(fund.fund_code) ? [] : [{
      type: 'line',
      name: fund.fund_name,
      data: fund.values,
      showSymbol: false,
      lineStyle: { width: 2, color: colors.value[index] },
      itemStyle: { color: colors.value[index] },
      areaStyle: index === 0 ? { color: colors.value[index], opacity: 0.075 } : undefined,
    }]),
  }
  chart.setOption(option, { notMerge: true })
}

function toggle(code: string) {
  if (hidden.value.includes(code)) {
    hidden.value = hidden.value.filter((item) => item !== code)
  } else if (hidden.value.length < props.analysis.funds.length - 1) {
    hidden.value = [...hidden.value, code]
  }
  draw()
}

onMounted(() => {
  if (!chartElement.value) return
  chart = init(chartElement.value)
  draw()
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(chartElement.value)
})

watch(() => props.analysis, () => {
  hidden.value = []
  draw()
})

onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
})
</script>

<template>
  <div class="d-flex flex-wrap gap-1" aria-label="显示或隐藏基金曲线">
    <button
      v-for="(fund, index) in analysis.funds"
      :key="fund.fund_code"
      type="button"
      class="btn btn-sm d-inline-flex align-items-center gap-2"
      :class="{ 'text-decoration-line-through text-body-secondary': hidden.includes(fund.fund_code) }"
      :aria-pressed="!hidden.includes(fund.fund_code)"
      @click="toggle(fund.fund_code)"
    >
      <span class="legend-key" :style="{ backgroundColor: colors[index] }" aria-hidden="true" />
      {{ fund.fund_name }}
    </button>
  </div>
  <div ref="chartElement" class="nav-chart" role="img" aria-label="共同净值日期的单位净值变化曲线" />
</template>

<style scoped>
.nav-chart { width: 100%; height: clamp(250px, 32vw, 360px); }
.legend-key { width: 12px; height: 3px; border-radius: 2px; }
</style>
