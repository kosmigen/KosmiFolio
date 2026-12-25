<script setup lang="ts">
import { cilCheck, cilMagnifyingGlass, cilPlus, cilX } from '@coreui/icons'
import { CIcon } from '@coreui/icons-vue'
import { CButton, CSpinner } from '@coreui/vue'
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { demoCodes } from '../api/analyses'
import { getRecentFunds, getWatchlist, searchFunds, type FundChoice } from '../api/research'

const props = defineProps<{ busy: boolean; hasResult: boolean; demo: boolean }>()
const emit = defineEmits<{ preview: []; restart: [] }>()
const funds = defineModel<FundChoice[]>({ required: true })
const demoFunds = demoCodes.map((code, i) => ({ code, name: '示例基金 ' + 'ABC'[i] }))
const favorites = ref<FundChoice[]>([])
const recent = ref<FundChoice[]>([])
const input = ref<HTMLInputElement>()
const query = ref('')
const term = computed(() => query.value.trim())
const expanded = ref(false)
const showPicker = computed(() => !props.hasResult || !funds.value.length || expanded.value)
const matches = ref<FundChoice[]>([])
const searching = ref(false)
const error = ref('')
const active = ref(-1)
const selected = computed(() => new Set(funds.value.map(item => item.code)))
const local = computed(() => {
  const seen = new Set(favorites.value.map(item => item.code))
  return [...favorites.value, ...recent.value.filter(item => !seen.has(item.code))]
})
const remainingFavorites = computed(() => favorites.value.filter(item => !selected.value.has(item.code)).length)
const suggestions = computed(() => {
  const key = term.value.toLowerCase()
  if (!key) return (props.demo ? demoFunds : local.value).filter(item => !selected.value.has(item.code))
  const items = new Map<string, FundChoice>()
  for (const item of local.value) {
    if (item.code.startsWith(key) || item.name.toLowerCase().includes(key)) items.set(item.code, item)
  }
  for (const item of demoFunds) {
    if (item.code === key || (key.startsWith('示例') && item.name.toLowerCase().includes(key))) items.set(item.code, item)
  }
  for (const item of matches.value) items.set(item.code, item)
  if (/^\d{6}$/.test(key) && !items.has(key)) items.set(key, { code: key, name: key })
  return Array.from(items.values()).sort((a, b) => Number(b.code === key) - Number(a.code === key))
})
const pastedCodes = computed(() => term.value.split(/[，,、；;\s]+/).filter(Boolean))
const isBatch = computed(() => pastedCodes.value.length > 1 && pastedCodes.value.every(code => /^\d{6}$/.test(code)))

function loadRecent() {
  void getRecentFunds().then(items => { recent.value = items }).catch(() => {})
}
onMounted(() => {
  void getWatchlist().then(rows => {
    favorites.value = rows.filter(item => item.mode === 'live').map(({ code, name }) => ({ code, name }))
  }).catch(() => {})
  loadRecent()
})
watch(() => props.hasResult, hasResult => { if (!hasResult) loadRecent() })

watch(term, (value, _, cleanup) => {
  active.value = -1
  matches.value = []
  error.value = ''
  searching.value = false
  if (!value || props.demo || demoCodes.includes(value) || isBatch.value || /^示例/.test(value)) return
  if (value.length > 64) {
    error.value = '请检查基金代码或缩短搜索词。'
    return
  }
  searching.value = true
  let valid = true
  const timer = window.setTimeout(async () => {
    try {
      const results = await searchFunds(value)
      if (valid) matches.value = results
    } catch (cause) {
      if (valid && !suggestions.value.length) error.value = cause instanceof Error ? cause.message : '检索失败'
    } finally {
      if (valid) searching.value = false
    }
  }, 240)
  cleanup(() => { valid = false; window.clearTimeout(timer) })
})

function hide() {
  query.value = ''
  error.value = ''
  expanded.value = false
}

async function show() {
  expanded.value = true
  await nextTick()
  input.value?.focus()
}

function remove(code: string) {
  error.value = ''
  funds.value = funds.value.filter(item => item.code !== code)
}

function add(items: FundChoice[]) {
  if (props.busy) return
  const next = [...funds.value, ...items]
  const codes = new Set(next.map(item => item.code))
  if (codes.size !== next.length) {
    error.value = '基金已选，请勿重复添加。'
    return
  }
  if (next.some(item => demoCodes.includes(item.code)) && next.some(item => !demoCodes.includes(item.code))) {
    error.value = '示例与公开基金不能混用。'
    return
  }
  funds.value = next
  query.value = ''
  error.value = ''
  active.value = -1
  if (!demoCodes.includes(next[0].code)) input.value?.focus({ preventScroll: true })
}

function addBatch() {
  const known = new Map([...local.value, ...demoFunds].map(item => [item.code, item]))
  add(pastedCodes.value.map(code => known.get(code) ?? { code, name: code }))
}

function onPaste(event: ClipboardEvent) {
  // Single-line inputs otherwise concatenate codes copied from spreadsheet rows.
  const value = event.clipboardData?.getData('text/plain')
  if (!input.value || !value || !/[\r\n]/.test(value)) return
  event.preventDefault()
  input.value.setRangeText(value.replace(/[\r\n]+/g, ' '), input.value.selectionStart ?? 0, input.value.selectionEnd ?? 0, 'end')
  query.value = input.value.value
}

function onKey(event: KeyboardEvent) {
  if (event.isComposing || props.busy) return
  if (event.key === 'Escape') {
    if (query.value) query.value = ''
    else hide()
  }
  if (event.key === 'Enter') {
    event.preventDefault()
    if (isBatch.value) return addBatch()
    const item = suggestions.value[active.value] ?? suggestions.value.find(it => it.code === term.value)
      ?? (term.value && suggestions.value.length === 1 && !searching.value ? suggestions.value[0] : undefined)
    if (item) add([item])
    return
  }
  if (!['ArrowDown', 'ArrowUp'].includes(event.key) || !suggestions.value.length) return
  event.preventDefault()
  const count = suggestions.value.length
  active.value = event.key === 'ArrowDown' ? (active.value + 1) % count : (active.value <= 0 ? count : active.value) - 1
  document.getElementById('option-' + suggestions.value[active.value].code)?.scrollIntoView({ block: 'nearest' })
}

defineExpose({ hide, show })
</script>

<template>
  <div class="picker">
    <div class="d-flex flex-wrap align-items-center gap-2 mb-3">
      <h2 class="h5 mb-0">选择基金</h2>
      <span class="count" aria-live="polite">{{ funds.length }} 只</span>
      <button v-if="hasResult && !showPicker && (!demo || funds.length < demoFunds.length)" type="button"
        class="fund-tag add" aria-label="添加基金" :disabled="busy" @click="show">
        <CIcon :icon="cilPlus" size="sm" /><span>添加基金</span>
      </button>
      <CButton v-if="!hasResult && !funds.length" type="button" color="link" size="sm" class="ms-auto" :disabled="busy" @click="emit('preview')">查看示例</CButton>
      <CButton v-else type="button" color="link" class="ms-auto" size="sm" :disabled="busy" @click="emit('restart')">
        {{ demo ? '退出示例' : hasResult ? '新对比' : '清空' }}
      </CButton>
    </div>
    <div v-if="funds.length" class="selection d-flex flex-wrap gap-2" :class="{ 'mb-3': showPicker && (!demo || suggestions.length) }">
      <button v-for="fund in funds" :key="fund.code" class="fund-tag" type="button" :disabled="busy"
        :aria-label="'移除 ' + fund.name + (fund.name === fund.code ? '' : ' ' + fund.code)" @click="remove(fund.code)">
        <span class="text-truncate">{{ fund.name }}</span>
        <small v-if="fund.name !== fund.code">{{ fund.code }}</small>
        <CIcon :icon="cilX" size="sm" />
      </button>
    </div>
    <template v-if="showPicker">
      <div v-if="!demo" class="search-box">
        <label for="fund-search"><CIcon :icon="cilMagnifyingGlass" aria-hidden="true" />名称或代码</label>
        <input id="fund-search" ref="input" v-model="query" autocomplete="off" :disabled="busy"
          role="combobox" aria-autocomplete="list" aria-controls="fund-options"
          :aria-expanded="suggestions.length > 0" :aria-activedescendant="active >= 0 ? 'option-' + suggestions[active]?.code : undefined"
          @paste="onPaste" @keydown="onKey" />
        <CSpinner v-if="searching" size="sm" aria-label="检索中" />
        <button v-if="query || (hasResult && funds.length)" type="button" class="btn btn-sm" :disabled="busy"
          :aria-label="query ? '清空搜索' : '收起搜索'" @click="query ? query = '' : hide()"><CIcon :icon="cilX" /></button>
      </div>
      <CButton v-if="isBatch" class="mt-2" color="primary" variant="outline" size="sm" :disabled="busy" @click="addBatch">
        添加 {{ pastedCodes.length }} 只
      </CButton>
      <div v-else id="fund-options" role="listbox" aria-label="可选基金" aria-multiselectable="true" class="options">
        <template v-for="(fund, index) of suggestions" :key="fund.code">
          <div v-if="!term && !demo && (index === 0 || index === remainingFavorites)" class="section-label" role="presentation">
            {{ index < remainingFavorites ? '我的自选' : '最近对比' }}
          </div>
          <button :id="'option-' + fund.code" class="option" :class="{ active: active === index }"
            type="button" role="option" :aria-selected="selected.has(fund.code)" :disabled="busy || selected.has(fund.code)" @click="add([fund])">
            <span>{{ fund.name }}</span>
            <small v-if="fund.name !== fund.code">{{ fund.code }}</small>
            <CIcon class="ms-auto" :icon="selected.has(fund.code) ? cilCheck : cilPlus" />
          </button>
        </template>
      </div>
      <p v-if="term && !isBatch && !suggestions.length && !searching && !error" class="small text-body-secondary mt-2 mb-0" role="status">无匹配基金</p>
    </template>
    <p v-if="error" class="small text-danger mt-2 mb-0" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.picker .btn-link { padding-inline: 0; text-decoration: none; }
.count, small, .section-label { color: var(--cui-secondary-color); font-size: .8125rem; font-variant-numeric: tabular-nums; }
.count { padding: .125rem .5rem; border-radius: .4rem; background: var(--cui-tertiary-bg); }
.selection { max-height: 8rem; overflow-y: auto; scrollbar-width: thin; }
.fund-tag, .option, .search-box, .search-box label { display: flex; align-items: center; gap: .55rem; }
.fund-tag { max-width: 100%; padding: .42rem .6rem; font-size: .875rem; background: #edf1ff; border: 1px solid #dbe2f9; color: #293f81; border-radius: .55rem; }
.fund-tag.add { background: transparent; border: 1px dashed #a5b5d0; }
.fund-tag:hover { border-color: #8c9dc9; }
.fund-tag small { color: #536797; }
.search-box { background: #fff; border: 1px solid #c8d1e0; border-radius: .65rem; padding-inline: .875rem .5rem; min-height: 3.125rem; }
.search-box:focus-within { border-color: #5275ca; box-shadow: 0 0 0 3px #e4edff; }
.search-box input { background: transparent; border: 0; outline: 0; min-width: 0; width: 100%; padding-block: .55rem; }
.search-box label { flex: none; cursor: text; padding-right: .8rem; font-size: .875rem; color: #53617b; border-right: 1px solid #dce1e9; }
.options { max-height: 15rem; overflow-y: auto; overscroll-behavior: contain; }
.section-label { padding: 1rem .375rem .25rem; }
.option { width: 100%; background: none; border: 0; border-radius: .5rem; color: #232f48; padding: .65rem .55rem; font-size: .925rem; text-align: left; }
.option span { overflow-wrap: anywhere; }
.option:hover, .option.active, .option[aria-selected=true] { background: #f1f5fe; }
.option .icon { color: #3457a8; }
.picker :deep(svg), small { flex-shrink: 0; }
@container (max-width: 345px) {
  .fund-tag.add { padding: .625rem; }
  .fund-tag.add span { display: none; }
}
</style>
