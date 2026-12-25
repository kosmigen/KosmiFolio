import { createRouter, createWebHashHistory } from 'vue-router'
import ResearchView from './views/ResearchView.vue'

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'compare', component: ResearchView, meta: { title: '基金对比' } },
    {
      path: '/watchlist', name: 'watchlist', meta: { title: '自选基金池' },
      component: () => import('./views/WatchlistView.vue'),
    },
    {
      path: '/screening', name: 'screening', meta: { title: '条件筛选' },
      component: () => import('./views/ScreeningView.vue'),
    },
    {
      path: '/analyses', name: 'history', meta: { title: '分析记录' },
      component: () => import('./views/HistoryView.vue'),
    },
  ],
})
