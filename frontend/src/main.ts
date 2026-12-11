import { createApp } from 'vue'
import DefaultLayout from './layouts/DefaultLayout.vue'
import { router } from './router'
import './styles/coreui.scss'

createApp(DefaultLayout).use(router).mount('#app')
