import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/suppliers'
  },
  {
    path: '/suppliers',
    name: 'Suppliers',
    component: () => import('../views/Suppliers.vue')
  },
  {
    path: '/parts',
    name: 'Parts',
    component: () => import('../views/Parts.vue')
  },
  {
    path: '/inquiries',
    name: 'Inquiries',
    component: () => import('../views/Inquiries.vue')
  },
  {
    path: '/quotations',
    name: 'Quotations',
    component: () => import('../views/Quotations.vue')
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
