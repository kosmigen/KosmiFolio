<script setup lang="ts">
import { CBadge, CButton, CCard, CCardBody, CCardFooter, CCardHeader, CFormInput, CInputGroup } from '@coreui/vue'
import { ref } from 'vue'

defineProps<{
  busy: boolean
  available: boolean
  modelEnabled: boolean
  messages: { role: 'user' | 'assistant'; text: string }[]
}>()
const emit = defineEmits<{ submit: [message: string] }>()
const message = ref('')

function send() {
  const text = message.value.trim()
  if (text) {
    emit('submit', text)
    message.value = ''
  }
}
</script>

<template>
  <CCard>
    <CCardHeader class="d-flex flex-wrap justify-content-between align-items-center gap-2">
      <h2 class="h6 mb-0">研究助手</h2>
      <CBadge :color="modelEnabled ? 'success' : 'secondary'">{{ modelEnabled ? '已接入模型' : '本地规则模式' }}</CBadge>
    </CCardHeader>
    <CCardBody>
      <p class="small text-body-secondary mb-3">调整当前的比较区间或移除基金。</p>
      <div class="d-flex flex-wrap gap-2">
        <CButton size="sm" color="secondary" variant="outline" :disabled="busy || !available" @click="emit('submit', '改成近三年')">改成近三年</CButton>
        <CButton size="sm" color="secondary" variant="outline" :disabled="busy || !available" @click="emit('submit', '删掉第二只')">删掉第二只</CButton>
      </div>
      <ol v-if="messages.length" class="list-unstyled d-grid gap-2 mt-3 mb-0 small" aria-live="polite">
        <li v-for="(item, index) in messages" :key="index" class="rounded p-2 text-break" :class="item.role === 'user' ? 'bg-primary-subtle ms-3' : 'bg-body-tertiary me-3'">
          {{ item.text }}
        </li>
      </ol>
    </CCardBody>
    <CCardFooter>
      <form @submit.prevent="send">
        <label class="visually-hidden" for="followup">对当前结果追问</label>
        <CInputGroup>
          <CFormInput id="followup" v-model="message" placeholder="对当前结果追问…" maxlength="500" :disabled="!available || busy" />
          <CButton type="submit" color="primary" :disabled="!available || busy || !message.trim()">发送</CButton>
        </CInputGroup>
      </form>
    </CCardFooter>
  </CCard>
</template>
