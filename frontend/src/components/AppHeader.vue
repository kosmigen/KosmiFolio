<script setup lang="ts">
// Adapted from CoreUI Free Vue Admin Template v5.6.0. See frontend/public/licenses/coreui.txt.
import { cilHome, cilMenu } from '@coreui/icons'
import { CIcon } from '@coreui/icons-vue'
import { CBreadcrumb, CBreadcrumbItem, CContainer, CHeader, CHeaderToggler } from '@coreui/vue'
import { useRoute, useRouter } from 'vue-router'

defineProps<{ sidebarVisible: boolean }>()
const emit = defineEmits<{ toggleSidebar: [] }>()
const route = useRoute()
const router = useRouter()
</script>

<template>
  <CHeader position="sticky" class="mb-4 p-0">
    <CContainer class="justify-content-start gap-3 px-3 px-md-4" fluid>
      <CHeaderToggler
        aria-label="切换侧边栏"
        aria-controls="workspace-sidebar"
        :aria-expanded="sidebarVisible"
        @click="emit('toggleSidebar')"
      >
        <CIcon :icon="cilMenu" size="lg" />
      </CHeaderToggler>
      <h1 v-if="route.name === 'compare' || route.name === 'screening'" class="h5 mb-0">
        <RouterLink class="text-reset text-decoration-none" :to="{ name: route.name }">{{ route.meta.title }}</RouterLink>
      </h1>
      <CBreadcrumb v-else class="mb-0" aria-label="当前位置">
        <CBreadcrumbItem :href="router.resolve({ name: 'compare' }).href">
          <CIcon :icon="cilHome" aria-hidden="true" />
          <span class="visually-hidden">基金对比</span>
        </CBreadcrumbItem>
        <CBreadcrumbItem active>{{ route.meta.title }}</CBreadcrumbItem>
      </CBreadcrumb>
      <div id="agent-actions" class="ms-auto" />
    </CContainer>
  </CHeader>
</template>
