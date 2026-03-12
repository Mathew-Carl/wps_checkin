<script setup>
import { ref, onUnmounted } from 'vue'
import { wpsApi } from '@/api'
import { ElMessage } from 'element-plus'

const qrcode = ref('')
const loading = ref(false)
const checking = ref(false)
const status = ref('')
const pollTimer = ref(null)

const stopPolling = () => {
  if (pollTimer.value) {
    clearInterval(pollTimer.value)
    pollTimer.value = null
  }
}

const startPolling = () => {
  if (pollTimer.value) return
  pollTimer.value = setInterval(() => {
    if (checking.value || !qrcode.value) return
    checkLogin()
  }, 3000)
}

const getQrcode = async () => {
  loading.value = true
  status.value = ''
  try {
    const res = await wpsApi.getQrcode()
    qrcode.value = res.data.qrcode_url
    ElMessage.success(res.data.message || '二维码已生成，请使用WPS APP扫码')
    startPolling()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '获取二维码失败')
  } finally {
    loading.value = false
  }
}

const checkLogin = async () => {
  checking.value = true
  try {
    const res = await wpsApi.checkLogin()
    const nextStatus = res.data.status
    if (nextStatus === 'success') {
      status.value = 'success'
      ElMessage.success('Cookie获取成功！')
      qrcode.value = ''
      stopPolling()
    } else if (nextStatus === 'wait') {
      status.value = 'wait'
    } else {
      status.value = 'failed'
      qrcode.value = ''
      ElMessage.error(res.data.error || '检查失败')
      stopPolling()
    }
  } catch (e) {
    status.value = 'failed'
    ElMessage.error(e.response?.data?.detail || '检查失败')
    stopPolling()
  } finally {
    checking.value = false
  }
}

onUnmounted(() => {
  stopPolling()
})
</script>

<template>
  <div>
    <h2 style="margin-bottom:24px">获取Cookie</h2>

    <el-alert type="warning" :closable="false" style="margin-bottom:24px">
      请使用微信扫描二维码登录，登录成功后点击"检查登录状态"获取Cookie
    </el-alert>

    <el-card>
      <div style="text-align:center">
        <div v-if="qrcode" style="margin:20px 0">
          <img :src="qrcode" alt="二维码" style="max-width:200px" />
        </div>
        <div v-else style="width:200px;height:200px;background:#f5f5f5;margin:20px auto;display:flex;align-items:center;justify-content:center;border:1px solid #ddd">
          <span style="color:#999">点击下方按钮获取二维码</span>
        </div>

        <div v-if="status === 'success'" style="margin:16px 0">
          <el-tag type="success" size="large">Cookie获取成功！</el-tag>
        </div>

        <div style="margin-top:20px">
          <el-button type="primary" @click="getQrcode" :loading="loading">获取二维码</el-button>
          <el-button @click="checkLogin" :loading="checking" :disabled="!qrcode">检查登录状态</el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>
