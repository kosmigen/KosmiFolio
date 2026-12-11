import { createRouter, createWebHashHistory } from 'vue-router'
import ResearchView from './views/ResearchView.vue'

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'compare', component: ResearchView, meta: { title: '基金对比' } },
    {
      path: '/analyses', name: 'history', meta: { title: '分析记录' },
      component: () => import('./views/HistoryView.vue'),
    },
  ],
})
