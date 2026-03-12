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
      <div style="color:#fff;padding:20px;font-size:18px;text-align:center">WPS打卡</div>
      <el-menu background-color="#304156" text-color="#bfcbd9" active-text-color="#409EFF" router>
        <el-menu-item index="/user/home">🏠 首页</el-menu-item>
        <el-menu-item index="/user/task">⚙️ 打卡配置</el-menu-item>
        <el-menu-item index="/user/profile">👤 个人信息</el-menu-item>
        <el-menu-item index="/user/cookie">🍪 获取Cookie</el-menu-item>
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
