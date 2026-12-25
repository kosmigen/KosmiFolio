<script setup lang="ts">
// Adapted from CoreUI Free Vue Admin Template v5.6.0. See frontend/public/licenses/coreui.txt.
import { cilChartLine, cilFilter, cilHistory, cilStar } from '@coreui/icons'
import { CIcon } from '@coreui/icons-vue'
import { CCloseButton, CSidebar, CSidebarBrand, CSidebarHeader, CSidebarNav } from '@coreui/vue'

const visible = defineModel<boolean>('visible', { required: true })
const emit = defineEmits<{ navigate: [] }>()
</script>

<template>
  <CSidebar
    id="workspace-sidebar"
    class="border-end"
    color-scheme="dark"
    size="sm"
    position="fixed"
    :visible="visible"
    @visible-change="visible = $event"
  >
    <CSidebarHeader class="border-bottom">
      <CSidebarBrand class="brand">
        <img src="/mark.svg" width="32" height="32" alt="" />
        <img class="wordmark" src="../assets/wordmark.svg" width="119" height="25" alt="KosmiFolio" />
      </CSidebarBrand>
      <CCloseButton class="d-lg-none" dark aria-label="关闭菜单" @click="visible = false" />
    </CSidebarHeader>
    <CSidebarNav aria-label="工作台导航">
      <li class="nav-item">
        <RouterLink :to="{ name: 'compare' }" class="nav-link" active-class="active" @click="emit('navigate')">
          <CIcon custom-class-name="nav-icon" :icon="cilChartLine" />基金对比
        </RouterLink>
      </li>
      <li class="nav-item">
        <RouterLink :to="{ name: 'watchlist' }" class="nav-link" active-class="active" @click="emit('navigate')">
          <CIcon custom-class-name="nav-icon" :icon="cilStar" />自选基金池
        </RouterLink>
      </li>
      <li class="nav-item">
        <RouterLink :to="{ name: 'screening' }" class="nav-link" active-class="active" @click="emit('navigate')">
          <CIcon custom-class-name="nav-icon" :icon="cilFilter" />条件筛选
        </RouterLink>
      </li>
      <li class="nav-item">
        <RouterLink :to="{ name: 'history' }" class="nav-link" active-class="active" @click="emit('navigate')">
          <CIcon custom-class-name="nav-icon" :icon="cilHistory" />分析记录
        </RouterLink>
      </li>
    </CSidebarNav>
  </CSidebar>
</template>

<style scoped>
.brand { display: flex; align-items: center; gap: .5rem; min-width: 0; }
.wordmark { min-width: 0; height: auto; }
@media (max-width: 991.98px) {
  .sidebar-header { padding-inline: .75rem; }
  .brand { margin-right: .375rem; }
  .brand img:first-child { width: 26px; height: 26px; }
}
</style>
