<script setup lang="ts">
import { cilArrowTop, cilBolt, cilChatBubble, cilFullscreen, cilFullscreenExit, cilPlus } from '@coreui/icons'
import { CIcon } from '@coreui/icons-vue'
import { CButton, CCard, CDropdown, CDropdownItem, CDropdownMenu, CDropdownToggle, CSpinner } from '@coreui/vue'
import { computed, nextTick, ref, watch } from 'vue'
import type { AnalysisResult } from '../api/analyses'
import type { FundChoice, ScreeningResult } from '../api/research'
import { percentage, reportFor, type ChatMessage } from './chat'

const props = defineProps<{
  screening?: boolean
  result?: AnalysisResult | ScreeningResult
  selection?: FundChoice[]
  draft?: boolean
  busy: boolean
  available: boolean
  modelEnabled: boolean
  messages: ChatMessage[]
}>()
const emit = defineEmits<{ submit: [message: string]; selectFunds: [] }>()
const message = ref('')
const conversation = ref<HTMLOListElement>()
const input = ref<HTMLTextAreaElement>()
const dialog = ref<HTMLDialogElement>()
const expandButton = ref<HTMLButtonElement>()
const mobileButton = ref<HTMLButtonElement>()
const expanded = ref(false)
let selecting = false
const waiting = computed(() => props.busy && props.messages.at(-1)?.role === 'user')
const canRemoveSecond = computed(() => (props.result?.funds.length ?? props.selection?.length ?? 0) > 1)
const transcript = computed<ChatMessage[]>(() => {
  if (props.messages.length || !expanded.value || !props.result) return props.messages
  return [{ role: 'assistant', text: props.screening ? '当前筛选' : '当前对比', report: reportFor(props.result) }]
})

function send() {
  const text = message.value.trim()
  if (props.busy || !text) return
  if (!props.available) {
    selectFunds()
    return
  }
  emit('submit', text)
  message.value = ''
}

function enter(event: KeyboardEvent) {
  if (event.isComposing || event.shiftKey) return
  event.preventDefault()
  send()
}

function selectFunds() {
  if (expanded.value) {
    selecting = true
    dialog.value?.close()
  } else emit('selectFunds')
}

async function toggle() {
  if (expanded.value) return dialog.value?.close()
  expanded.value = true
  await nextTick()
  dialog.value?.showModal()
  input.value?.focus()
}

async function restore() {
  expanded.value = false
  await nextTick()
  if (selecting) {
    selecting = false
    emit('selectFunds')
  } else {
    const trigger = mobileButton.value?.offsetWidth ? mobileButton.value : expandButton.value
    trigger?.focus({ preventScroll: true })
  }
}

function scrollToReply() {
  const list = conversation.value
  if (list) list.scrollTop = list.scrollHeight
}
watch([() => props.messages.length, waiting, expanded], scrollToReply, { flush: 'post' })
</script>

<template>
  <aside class="agent-area" aria-label="研究助手">
    <Teleport defer to="#agent-actions">
      <button ref="mobileButton" type="button" class="mobile-agent btn btn-sm" aria-haspopup="dialog" @click="toggle">
        <CIcon :icon="cilChatBubble" aria-hidden="true" /> 研究助手
      </button>
    </Teleport>
    <dialog ref="dialog" aria-label="研究助手" @close="restore" />
    <Teleport :to="dialog ?? 'body'" :disabled="!expanded">
      <CCard class="agent" :class="{ expanded, chatting: messages.length }">
        <header class="d-flex align-items-center gap-2">
          <span class="agent-mark"><CIcon :icon="cilChatBubble" size="lg" /></span>
          <h2 class="h5 mb-0">研究助手</h2>
          <span v-if="draft" class="agent-state">基于图表</span>
          <span v-else-if="modelEnabled" class="agent-state">已接入模型</span>
          <button ref="expandButton" class="btn btn-sm ms-auto" type="button"
            :aria-label="expanded ? '收起助手' : '放大助手'" @click="toggle">
            <CIcon :icon="expanded ? cilFullscreenExit : cilFullscreen" />
          </button>
        </header>

        <ol v-if="transcript.length" ref="conversation" aria-live="polite" aria-label="对话" class="conversation list-unstyled">
          <li v-for="(item, index) in transcript" :key="index">
            <div v-if="item.role === 'user'" class="question">{{ item.text }}</div>
            <article v-else-if="item.report" class="reply" :aria-label="item.text">
              <div class="d-flex flex-wrap gap-2 align-items-center">
                <strong>{{ item.report.title }}</strong>
                <span v-if="item.report.demo" class="demo">示例</span>
              </div>
              <div class="dates">{{ item.report.dates }}</div>
              <table v-if="item.report.rows.length">
                <thead><tr><th>基金</th><th>区间变化</th><th>最大回撤</th></tr></thead>
                <tbody>
                  <tr v-for="row in item.report.rows" :key="row.code">
                    <th scope="row">{{ row.name }}<small v-if="row.name !== row.code">{{ row.code }}</small></th>
                    <td :class="{ gain: (row.change ?? 0) > 0, loss: (row.change ?? 0) < 0 }">{{ percentage(row.change) }}</td>
                    <td :class="{ loss: (row.drawdown ?? 0) < 0 }">{{ percentage(row.drawdown) }}</td>
                  </tr>
                </tbody>
              </table>
              <div v-if="item.report.more" class="dates">另有 {{ item.report.more }} 只入选</div>
              <div v-for="note in item.report.notes" :key="note" class="note">{{ note }}</div>
            </article>
            <div v-else class="answer" :class="{ failure: item.error }">{{ item.text }}</div>
          </li>
          <li v-if="waiting" role="status"><CSpinner size="sm" /> 分析中…</li>
        </ol>
        <div v-else-if="expanded" class="starting">
          <template v-if="selection?.length">
            <div v-for="fund in selection" :key="fund.code" class="context-fund">
              {{ fund.name }} <small v-if="fund.name !== fund.code">{{ fund.code }}</small>
            </div>
            <CButton color="primary" :disabled="busy" @click="emit('submit', '对比已选基金')">对比已选基金</CButton>
          </template>
          <CButton v-else-if="!screening" color="primary" :disabled="busy" @click="selectFunds">
            <CIcon :icon="cilPlus" /> 选择基金
          </CButton>
          <CButton v-else-if="available" color="primary" :disabled="busy" @click="emit('submit', '近一年回撤不超过15%，按区间变化取前5只')">
            近一年 · 回撤 ≤ 15% · 区间变化前 5
          </CButton>
          <RouterLink v-else class="btn btn-primary" :to="{ name: 'watchlist' }">添加自选</RouterLink>
        </div>

        <form class="composer" @submit.prevent="send">
          <label class="visually-hidden" for="followup">{{ screening ? '筛选条件' : '对比追问' }}</label>
          <textarea id="followup" ref="input" v-model="message" rows="3" maxlength="500"
            :disabled="screening && !available" :readonly="busy" @keydown.enter="enter" />
          <div class="d-flex align-items-center gap-2">
            <CButton v-if="!available && !screening && !expanded" type="button" size="sm" variant="ghost" color="primary"
              :disabled="busy" @click="selectFunds"><CIcon :icon="cilPlus" /> 选择基金</CButton>
            <RouterLink v-else-if="!available && screening && !expanded" class="btn btn-sm btn-ghost-primary" :to="{ name: 'watchlist' }">添加自选</RouterLink>
            <CDropdown v-else-if="available" direction="dropup">
              <CDropdownToggle color="primary" variant="ghost" size="sm" :disabled="busy">
                <CIcon :icon="cilBolt" /> 快捷操作
              </CDropdownToggle>
              <CDropdownMenu>
                <CDropdownItem v-if="screening" as="button" type="button" @click="emit('submit', '近一年回撤不超过15%，按区间变化取前5只')">
                  近一年 · 回撤 ≤ 15% · 区间变化前 5
                </CDropdownItem>
                <template v-else>
                  <CDropdownItem v-if="!result" as="button" type="button" @click="emit('submit', '对比已选基金')">对比已选基金</CDropdownItem>
                  <CDropdownItem as="button" type="button" @click="emit('submit', '改成近三年')">切换至近三年</CDropdownItem>
                  <CDropdownItem v-if="canRemoveSecond" as="button" type="button" @click="emit('submit', '删掉第二只')">移除第二只</CDropdownItem>
                </template>
              </CDropdownMenu>
            </CDropdown>
            <CButton type="submit" color="primary" class="send ms-auto" :disabled="!available || busy || !message.trim()">
              发送 <CIcon :icon="cilArrowTop" />
            </CButton>
          </div>
        </form>
      </CCard>
    </Teleport>
  </aside>
</template>

<style scoped>
.agent-area { min-width: 0; }
.agent {
  --cui-card-bg: #f6f9ff;
  --cui-card-border-color: #d0dced;
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
  padding: 1.15rem;
  background: linear-gradient(150deg, #e9f0fe 0%, #f5f8ff 50%, #f1f5fb 100%);
}
.agent-mark { background: #224487; color: #fff; width: 2.2rem; height: 2.2rem; border-radius: .7rem; display: grid; place-items: center; }
.agent h2 { color: #192e57; letter-spacing: .01em; }
.agent-state, .dates, .reply small { color: #5e6e85; font-size: .8rem; font-weight: 400; }
.composer { background: #fff; border: 1px solid #d3ddec; padding: .7rem; border-radius: .9rem; box-shadow: 0 3px 8px #1f427209; display: flex; flex-direction: column; }
.composer:focus-within { border-color: #6790df; box-shadow: 0 0 0 3px #dae5fa; }
textarea { width: 100%; min-height: 5.8rem; max-height: 10rem; field-sizing: content; padding: .2rem .4rem; background: transparent; line-height: 1.65; border: 0; outline: 0; resize: none; color: #142547; font-size: 1rem; }
.send { display: flex; gap: .4rem; align-items: center; border-radius: .65rem; padding: .48rem .85rem; font-size: .925rem; }
.conversation { display: flex; flex-direction: column; gap: .95rem; margin: 0; padding-right: .125rem; max-height: clamp(14rem, 100dvh - 23.5rem, 38rem); overflow-y: auto; overscroll-behavior: contain; scrollbar-width: thin; line-height: 1.65; }
.chatting textarea { min-height: 4.5rem; }
.question, .answer { white-space: pre-wrap; overflow-wrap: anywhere; border-radius: .9rem; padding: .6rem .9rem; }
.question { background: #244584; color: #fff; border-bottom-right-radius: .2rem; max-width: 90%; margin-left: auto; width: fit-content; }
.answer, .reply { color: #1e3052; background: #fff; border: 1px solid #dae3f0; border-bottom-left-radius: .2rem; }
.failure, .note { color: #8b4c19; }
.reply { border-radius: .9rem; padding: .9rem; font-variant-numeric: tabular-nums; }
.dates { margin-top: .15rem; }
.demo { border-radius: .33rem; padding: .05rem .4rem; background: #edf1f7; color: #4d5b72; font-size: .74rem; }
.reply table { width: 100%; margin-top: .65rem; font-size: .925rem; }
.reply th { font-weight: 500; text-align: left; overflow-wrap: anywhere; }
.reply small { display: block; }
.reply thead th { color: #65738a; font-size: .8rem; padding-bottom: .25rem; }
.reply :is(td, th:not(:first-child)) { padding-left: .6rem; white-space: nowrap; text-align: right; }
.reply tbody tr { border-top: 1px solid #edf0f5; }
.reply tbody :is(td, th) { padding-block: .45rem; }
.reply td { font-weight: 600; }
.gain { color: #087859; }
.loss { color: #bc3c45; }
.note { font-size: .82rem; }
dialog { padding: 0; width: min(48rem, 95vw); border: 0; border-radius: 1rem; max-height: 96dvh; }
dialog::backdrop { background: rgb(15 26 50 / 40%); backdrop-filter: blur(3px); }
.agent.expanded { height: min(88dvh, 52rem); gap: 1.5rem; padding: clamp(1rem, 3vw, 2.25rem); }
.starting { display: flex; flex-direction: column; align-items: center; gap: 1rem; margin-block: auto; min-height: 0; overflow: auto; }
.context-fund { color: #253c68; }
.context-fund small { color: #64748b; margin-left: .35rem; }
.expanded .conversation { flex: 1 1 auto; max-height: none; }
.expanded .composer { flex-shrink: 0; }
.expanded .reply table { font-size: 1rem; }
.mobile-agent { display: none; }
.agent :deep(.dropdown-item) { max-width: min(17rem, 76vw); white-space: normal; }
@media (max-width: 839.98px) {
  .mobile-agent { display: flex; align-items: center; gap: .45rem; background: #e9f0fe; color: #224487; padding: .5rem .75rem; border-radius: .65rem; }
  .agent-area { display: contents; }
  .agent:not(.expanded) { display: none; }
  dialog { width: 100%; max-width: none; max-height: none; border-radius: 0; }
  .agent.expanded { height: 100dvh; max-height: none; border-radius: 0; }
}
@media (min-width: 840px) {
  .agent:not(.expanded) { position: sticky; top: 5.25rem; }
  .agent:not(.chatting):not(.expanded) textarea { min-height: 8.5rem; }
}
@media (max-width: 575px) {
  .agent, .agent.expanded { padding: .9rem; gap: .75rem; }
  .reply { padding: .65rem; }
  .reply table, .expanded .reply table { font-size: .84rem; }
  .reply :is(td, th:not(:first-child)) { padding-left: .3rem; }
  textarea { min-height: 4.35rem; }
  .composer { padding: .5rem; }
  .send { padding: .4rem .55rem; }
}
</style>
