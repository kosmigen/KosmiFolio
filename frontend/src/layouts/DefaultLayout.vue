<script setup lang="ts">
// Adapted from CoreUI Free Vue Admin Template v5.6.0. See frontend/public/licenses/coreui.txt.
import { CContainer } from '@coreui/vue'
import { onBeforeUnmount, onMounted, ref } from 'vue'
import AppHeader from '../components/AppHeader.vue'
import AppSidebar from '../components/AppSidebar.vue'

const desktop = window.matchMedia('(min-width: 992px)')
const sidebarVisible = ref(desktop.matches)

function syncSidebar(event: MediaQueryListEvent) {
  sidebarVisible.value = event.matches
}

function navigate() {
  if (!desktop.matches) sidebarVisible.value = false
}

onMounted(() => desktop.addEventListener('change', syncSidebar))
onBeforeUnmount(() => desktop.removeEventListener('change', syncSidebar))
</script>

<template>
  <div>
    <AppSidebar v-model:visible="sidebarVisible" @navigate="navigate" />
    <div class="wrapper d-flex flex-column min-vh-100">
      <AppHeader :sidebar-visible="sidebarVisible" @toggle-sidebar="sidebarVisible = !sidebarVisible" />
      <main class="body flex-grow-1 pb-4">
        <CContainer class="px-3 px-md-4" fluid>
          <router-view />
        </CContainer>
      </main>
    </div>
  </div>
</template>
