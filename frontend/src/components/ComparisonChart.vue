<script setup lang="ts">
import { cilFullscreen, cilFullscreenExit } from '@coreui/icons'
import { CIcon } from '@coreui/icons-vue'
import { CTable, CTableBody, CTableDataCell, CTableHead, CTableHeaderCell, CTableRow } from '@coreui/vue'
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { init, use, type EChartsCoreOption, type EChartsType } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { AnalysisResult } from '../api/analyses'
import { percentage } from './chat'
import { fundStroke } from './fundColors'

use([LineChart, GridComponent, TooltipComponent, CanvasRenderer])

const props = defineProps<{ analysis: AnalysisResult }>()
const chartElement = ref<HTMLDivElement>()
const dialog = ref<HTMLDialogElement>()
const zoomButton = ref<HTMLButtonElement>()
const expanded = ref(false)
const hidden = shallowRef(new Set<string>())
// Assign styles before filtering so hiding a series can't recolor its neighbors.
const rows = computed(() => props.analysis.funds.map((fund, index) => ({ fund, ...fundStroke(index) })))
const visible = computed(() => rows.value.filter(({ fund }) => !hidden.value.has(fund.fund_code)))
const dense = computed(() => visible.value.length > 7)
const cursor = shallowRef<{ date: string; name: string; color: string; value: string; right: boolean; x: number; y: number }>()
let chart: EChartsType | undefined
let observer: ResizeObserver | undefined
let highlighted: string | undefined

function draw() {
  if (!chart || !chartElement.value) return
  const style = getComputedStyle(chartElement.value)
  const { effective_start: start, effective_end: end } = props.analysis
  const showYear = Date.parse(end) - Date.parse(start) > 366 * 86_400_000
  const coreui = (token: string) => style.getPropertyValue('--cui-' + token).trim()
  const option: EChartsCoreOption = {
    animation: false,
    grid: { top: 16, left: 54, right: 22, bottom: 34 },
    tooltip: {
      show: !dense.value,
      trigger: 'axis',
      renderMode: 'richText',
      confine: true,
      backgroundColor: coreui('body-bg'),
      borderColor: coreui('border-color'),
      textStyle: { color: coreui('body-color'), fontSize: 12 },
      valueFormatter: (value: unknown) => typeof value === 'number' ? percentage(value) : '—',
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: props.analysis.dates,
      axisPointer: { triggerEmphasis: false },
      axisLine: { lineStyle: { color: coreui('border-color') } },
      axisTick: { show: false },
      axisLabel: {
        color: coreui('secondary-color'), hideOverlap: true,
        formatter: (value: string) => showYear ? value.slice(0, 7) : value.slice(5),
      },
    },
    yAxis: {
      type: 'value',
      splitNumber: 5,
      axisLabel: { color: coreui('secondary-color'), formatter: '{value}%' },
      splitLine: { lineStyle: { color: '#e4e9f1', type: 'dashed' } },
    },
    series: visible.value.map(({ fund, color, dash }) => ({
      id: fund.fund_code,
      type: 'line',
      name: fund.fund_name,
      data: fund.values,
      showSymbol: false,
      lineStyle: { color, width: dense.value ? 2.35 : 2.9, type: dash.length ? dash : 'solid', join: 'round' },
      itemStyle: { color },
      emphasis: { focus: 'series', lineStyle: { width: 4.5, color, type: 'solid' } },
      blur: { lineStyle: { opacity: 0.14 } },
    })),
  }
  chart.setOption(option, { notMerge: true })
}

function highlight(code?: string) {
  if (code === highlighted) return
  if (highlighted) chart?.dispatchAction({ type: 'downplay', seriesId: highlighted })
  highlighted = code && !hidden.value.has(code) ? code : undefined
  if (highlighted) chart?.dispatchAction({ type: 'highlight', seriesId: highlighted })
}

function clearCursor() {
  cursor.value = undefined
  highlight()
}

// A long axis tooltip can cover the entire chart. Read the closest series
// at the pointed date, using the same coordinates and values as ECharts.
function inspect(event: PointerEvent) {
  if (!dense.value || !chart || !chartElement.value) return
  const box = chartElement.value.getBoundingClientRect()
  const point = [event.clientX - box.left, event.clientY - box.top]
  if (!chart.containPixel({ gridIndex: 0 }, point)) return clearCursor()
  const [index, y] = chart.convertFromPixel({ gridIndex: 0 }, point) as number[]
  const closest = visible.value.reduce((best, row) =>
    Math.abs(row.fund.values[index] - y) < Math.abs(best.fund.values[index] - y) ? row : best)
  const { fund, color } = closest
  const [px, py] = chart.convertToPixel({ gridIndex: 0 }, [index, fund.values[index]]) as number[]
  highlight(fund.fund_code)
  cursor.value = {
    date: props.analysis.dates[index], color, right: point[0] < box.width / 2, x: px, y: py,
    name: fund.fund_name === fund.fund_code ? fund.fund_name : fund.fund_name + ' ' + fund.fund_code,
    value: percentage(fund.values[index]),
  }
}

function toggle(code: string) {
  const next = new Set(hidden.value)
  if (next.has(code)) next.delete(code)
  else if (visible.value.length > 1) next.add(code)
  hidden.value = next
}

function isolate(code: string) {
  hidden.value = new Set(props.analysis.conditions.fund_codes.filter(item => item !== code))
}

async function zoom() {
  if (expanded.value) return dialog.value?.close()
  clearCursor()
  expanded.value = true
  await nextTick()
  dialog.value?.showModal()
  chart?.resize()
}

async function restore() {
  expanded.value = false
  clearCursor()
  await nextTick()
  chart?.resize()
  zoomButton.value?.focus({ preventScroll: true })
}

onMounted(() => {
  if (!chartElement.value) return
  chart = init(chartElement.value)
  draw()
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(chartElement.value)
})

watch(() => props.analysis, () => { hidden.value = new Set() })
watch(visible, () => {
  clearCursor()
  draw()
}, { flush: 'post' })

onBeforeUnmount(() => {
  observer?.disconnect()
  chart?.dispose()
})
</script>

<template>
  <dialog ref="dialog" aria-label="放大基金对比" @close="restore" />
  <Teleport :to="dialog ?? 'body'" :disabled="!expanded">
    <div class="comparison" :class="{ expanded }">
      <div class="d-flex flex-wrap align-items-center gap-2 mb-2">
        <slot />
        <button ref="zoomButton" class="btn btn-sm p-1" type="button" :aria-label="expanded ? '收起图表' : '放大图表'" @click="zoom">
          <CIcon :icon="expanded ? cilFullscreenExit : cilFullscreen" />
        </button>
      </div>
      <div class="plot" :class="{ dense }" @pointermove="inspect" @pointerdown="inspect" @pointerleave="clearCursor">
        <div ref="chartElement" class="nav-chart" role="img" :aria-label="'共同净值日期的单位净值变化曲线，显示 ' + visible.length + ' 只基金'" />
        <span v-if="cursor" class="point" :style="{ left: cursor.x + 'px', top: cursor.y + 'px', backgroundColor: cursor.color }" />
        <div v-if="cursor" class="readout" :class="{ right: cursor.right }" :style="{ borderColor: cursor.color }">
          <small>{{ cursor.date }}</small>
          <strong :style="{ color: cursor.color }">{{ cursor.value }}</strong>
          <div>{{ cursor.name }}</div>
        </div>
      </div>
      <div class="metrics-scroll">
        <CTable align="middle" class="metrics mb-0" hover>
          <caption class="visually-hidden">指标对比</caption>
          <CTableHead class="text-nowrap">
            <CTableRow>
              <CTableHeaderCell scope="col">
                <div v-if="hidden.size" class="visibility-controls">
                  <button type="button" class="btn btn-sm btn-link p-0 text-decoration-none" @click="hidden = new Set()">全部显示</button>
                  <span role="status">{{ visible.length }} / {{ rows.length }}</span>
                </div>
                <template v-else>基金</template>
              </CTableHeaderCell>
              <CTableHeaderCell scope="col" class="text-end">区间变化</CTableHeaderCell>
              <CTableHeaderCell scope="col" class="text-end">最大回撤</CTableHeaderCell>
              <CTableHeaderCell scope="col" class="text-end" aria-label="期末单位净值">期末净值</CTableHeaderCell>
            </CTableRow>
          </CTableHead>
          <CTableBody>
            <CTableRow v-for="{ fund, color, dash } in rows" :key="fund.fund_code"
              @mouseenter="highlight(fund.fund_code)" @mouseleave="highlight()" @focusin="highlight(fund.fund_code)" @focusout="highlight()">
              <CTableHeaderCell scope="row">
                <div class="fund-actions">
                  <button type="button" class="btn btn-sm d-flex align-items-center gap-2 p-0 text-start"
                    :class="{ 'text-decoration-line-through text-body-secondary': hidden.has(fund.fund_code) }"
                    :aria-pressed="!hidden.has(fund.fund_code)" @click="toggle(fund.fund_code)">
                    <svg class="legend-key flex-shrink-0" viewBox="0 0 30 6" aria-hidden="true">
                      <path d="M0 3H30" :stroke="color" stroke-width="4" :stroke-dasharray="dash.join(' ') || 'none'" />
                    </svg>
                    <span>
                      {{ fund.fund_name }}
                      <small v-if="fund.fund_name !== fund.fund_code" class="text-body-secondary">{{ fund.fund_code }}</small>
                      <span class="visually-hidden">曲线</span>
                    </span>
                  </button>
                  <button v-if="rows.length > 2" class="solo" type="button" :aria-label="'只看 ' + fund.fund_code"
                    :disabled="visible.length === 1 && !hidden.has(fund.fund_code)" @click="isolate(fund.fund_code)">只看</button>
                </div>
              </CTableHeaderCell>
              <CTableDataCell class="text-end" :class="{ 'text-success': fund.nav_change_pct > 0, 'text-danger': fund.nav_change_pct < 0 }">
                {{ percentage(fund.nav_change_pct) }}
              </CTableDataCell>
              <CTableDataCell class="text-end text-danger">{{ percentage(fund.max_drawdown_pct) }}</CTableDataCell>
              <CTableDataCell class="text-end">{{ fund.latest_nav.toFixed(4) }}</CTableDataCell>
            </CTableRow>
          </CTableBody>
        </CTable>
      </div>
      <slot name="warnings" />
    </div>
  </Teleport>
</template>

<style scoped>
.comparison { container-type: inline-size; }
.plot { position: relative; }
.nav-chart { width: 100%; height: clamp(265px, 56cqi, 400px); }
/* Only the closest-series picker handles dense plots. Native line hover
   can otherwise override its highlight at crossings and in dashed gaps. */
.dense .nav-chart { pointer-events: none; }
.point { position: absolute; pointer-events: none; width: 12px; height: 12px; border: 2px solid white; border-radius: 50%; transform: translate(-50%, -50%); }
.readout { position: absolute; top: 1rem; left: 1rem; max-width: min(16rem, 70%); padding: .55rem .75rem; border-left: 4px solid; background: #fffffff5; border-radius: .45rem; box-shadow: 0 3px 14px #253b5f22; font-size: .825rem; pointer-events: none; }
.readout.right { left: auto; right: 1rem; }
.readout strong { margin-left: .7rem; }
.visibility-controls { display: flex; align-items: center; gap: .5rem; font-size: .81rem; color: var(--cui-secondary-color); }
.metrics-scroll { position: relative; max-height: 17rem; overflow: auto; scrollbar-width: thin; }
.metrics thead { position: sticky; top: 0; z-index: 1; }
.metrics thead th { background: var(--cui-body-bg); }
.legend-key { width: 30px; height: 6px; }
.fund-actions { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .25rem; }
.fund-actions span { overflow-wrap: anywhere; }
.solo { background: transparent; border: 0; border-radius: .35rem; color: #405e90; font-size: .8rem; padding: .25rem .4rem; white-space: nowrap; }
.solo:hover { background: #e4eeff; }
.solo:disabled { opacity: .5; }
.metrics td { font-variant-numeric: tabular-nums; white-space: nowrap; }
dialog { width: min(95vw, 92rem); max-width: none; max-height: 96dvh; border: 0; border-radius: 1rem; padding: clamp(1rem, 2vw, 2rem); }
dialog::backdrop { background: rgb(15 26 50 / 40%); backdrop-filter: blur(3px); }
.expanded .nav-chart { height: clamp(235px, 52dvh, 52rem); }
.expanded .metrics-scroll { max-height: clamp(9rem, 26dvh, 26rem); }
@container (max-width: 545px) {
  .metrics td, .metrics th, .metrics button { font-size: .8125rem; }
  .metrics td, .metrics th { padding-inline: .125rem; }
  .metrics small { display: block; }
  .legend-key { width: 22px; }
}
@container (max-width: 340px) {
  .visibility-controls span { display: none; }
  .legend-key { width: 17px; }
  .metrics td, .metrics th, .metrics button { font-size: .78rem; }
}
</style>
