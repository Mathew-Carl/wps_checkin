<script setup>
import { ref, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '@/api'
import { ElMessage } from 'element-plus'

const countdown = ref(0)
let timer = null
const router = useRouter()
const form = ref({ email: '', password: '', verify_code: '' })
const loading = ref(false)

const sendVerifyCode = async () => {

  if (!form.value.email) {
    ElMessage.warning('请输入邮箱')
    return
  }
  if (countdown.value > 0) return
  try {
    await authApi.verifycode({ email: form.value.email })
    ElMessage.success('验证码已发送，请查收邮箱')
    countdown.value = 60
    timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) {
        clearInterval(timer)
      }
    }, 1000)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '发送验证码失败')
  }
}

const handleRegister = async () => {
  loading.value = true
  try {
    const { data } = await authApi.register({
      ...form.value,
      verify_code: parseInt(form.value.verify_code)
    })
    localStorage.setItem('token', data.access_token)
    localStorage.setItem('role', data.role)
    ElMessage.success('注册成功')
    router.push(data.redirect)
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '注册失败')
  } finally {
    loading.value = false
  }
}

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<template>
  <div class="auth-container">
    <el-card class="auth-card">
      <h2>注册账号</h2>
      <el-form @submit.prevent="handleRegister">
        <el-form-item>
          <el-input v-model="form.email" placeholder="邮箱" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="form.password" type="password" placeholder="密码" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="form.verify_code" placeholder="验证码">
            <template #append>
              <el-button type="primary" @click="sendVerifyCode" :disabled="countdown > 0">{{ countdown > 0 ? `${countdown}s 后重试` : '发送验证码' }}</el-button>
            </template>
          </el-input>
        </el-form-item>
        <el-button type="primary" native-type="submit" :loading="loading" style="width:100%">注册</el-button>
      </el-form>
      <p style="margin-top:16px;text-align:center">
        已有账号？<router-link to="/login">立即登录</router-link>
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
