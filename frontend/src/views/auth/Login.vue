<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '@/api'
import { ElMessage } from 'element-plus'

const router = useRouter()
const form = ref({ email: '', password: '' })
const loading = ref(false)

const handleLogin = async () => {
  loading.value = true
  try {
    const { data } = await authApi.login(form.value)
    localStorage.setItem('token', data.access_token)
    localStorage.setItem('role', data.role)
    ElMessage.success('登录成功')
    router.push(data.redirect)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-container">
    <el-card class="auth-card">
      <h2>WPS打卡系统</h2>
      <el-form @submit.prevent="handleLogin">
        <el-form-item>
          <el-input v-model="form.email" placeholder="邮箱" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="form.password" type="password" placeholder="密码" />
        </el-form-item>
        <el-button type="primary" native-type="submit" :loading="loading" style="width:100%">登录</el-button>
      </el-form>
      <p style="margin-top:16px;text-align:center">
        没有账号？<router-link to="/register">立即注册</router-link>
      </p>
    </el-card>
  </div>
</template>

<style scoped>
.auth-container { min-height: 100vh;
  background-image: url('https://t.alcy.cc/pc/');
  background-size: cover;      /* 关键：等比例缩放并铺满整个屏幕 */
  background-position: center; /* 关键：图片居中显示，裁掉边缘 */
  background-repeat: no-repeat; /* 防止图片太小时出现平铺重复 */
  display: flex; align-items: center; justify-content: center; }
.auth-card { width: 360px; }
.auth-card h2 { text-align: center; margin-bottom: 24px; }
</style>
