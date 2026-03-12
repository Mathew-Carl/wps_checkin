<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
const logout = () => {
  localStorage.removeItem('token')
  localStorage.removeItem('role')
  router.push('/login')
}
</script>

<template>
  <el-container style="min-height:100vh">
    <el-aside width="200px" style="background:#304156">
      <div style="color:#fff;padding:20px;font-size:18px;text-align:center">管理后台</div>
      <el-menu background-color="#304156" text-color="#bfcbd9" active-text-color="#409EFF" router>
        <el-menu-item index="/admin/dashboard">📊 仪表盘</el-menu-item>
        <el-menu-item index="/admin/users">👥 用户管理</el-menu-item>
      </el-menu>
    </el-aside>
    <el-main style="background:#f0f2f5">
      <div style="display:flex;justify-content:flex-end;margin-bottom:16px">
        <el-button @click="logout">退出登录</el-button>
      </div>
      <router-view />
    </el-main>
  </el-container>
</template>
