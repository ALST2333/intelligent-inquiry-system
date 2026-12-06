<template>
  <div class="app-container">
    <el-container>
      <el-aside width="200px" class="sidebar">
        <div class="logo">询价系统</div>
        <el-menu :default-active="activeMenu" class="menu" router>
          <el-menu-item index="/suppliers">
            <el-icon><User /></el-icon>
            <span>供应商管理</span>
          </el-menu-item>
          <el-menu-item index="/parts">
            <el-icon><Box /></el-icon>
            <span>零件管理</span>
          </el-menu-item>
          <el-menu-item index="/inquiries">
            <el-icon><EditPen /></el-icon>
            <span>询价单管理</span>
          </el-menu-item>
          <el-menu-item index="/quotations">
            <el-icon><Document /></el-icon>
            <span>报价单管理</span>
          </el-menu-item>
        </el-menu>
      </el-aside>
      <el-container>
        <el-header class="header">
          <span>{{ pageTitle }}</span>
        </el-header>
        <el-main class="main">
          <router-view></router-view>
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { User, Box, EditPen, Document } from '@element-plus/icons-vue'

const route = useRoute()

const activeMenu = computed(() => route.path)

const pageTitles = {
  '/suppliers': '供应商管理',
  '/parts': '零件管理',
  '/inquiries': '询价单管理',
  '/quotations': '报价单管理'
}

const pageTitle = computed(() => pageTitles[route.path] || '询价系统')
</script>

<style scoped>
.app-container {
  height: 100vh;
}

.sidebar {
  background-color: #2b3a4a;
  color: #fff;
}

.logo {
  font-size: 20px;
  font-weight: bold;
  text-align: center;
  padding: 20px;
  border-bottom: 1px solid #3d4f60;
}

.menu {
  border-right: none;
  height: calc(100vh - 70px);
}

.menu :deep(.el-menu-item) {
  color: #c0c4cc;
}

.menu :deep(.el-menu-item:hover),
.menu :deep(.el-menu-item.is-active) {
  background-color: #3d4f60;
  color: #fff;
}

.header {
  background-color: #fff;
  border-bottom: 1px solid #e6e6e6;
  padding: 0 20px;
  font-size: 18px;
  font-weight: bold;
}

.main {
  background-color: #f5f7fa;
}
</style>
