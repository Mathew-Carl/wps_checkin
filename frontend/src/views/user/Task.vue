<script setup>
import { ref, onMounted } from 'vue'
import { userApi } from '@/api'
import { ElMessage } from 'element-plus'

const form = ref({input_text:'', latitude: null, longitude: null, cron_schedule: '' })
const isActive = ref(false)
const loading = ref(true)
const saving = ref(false)

onMounted(async () => {
  try {
    const res = await userApi.getTaskConfig()
    form.value = {
      input_text: res.data.input_text || '',
      latitude: res.data.latitude || null,
      longitude: res.data.longitude || null,
      cron_schedule: res.data.cron_schedule || ''
    }
    isActive.value = res.data.is_active
  } finally {
    loading.value = false
  }
})

const saveConfig = async () => {
  saving.value = true
  try {
    await userApi.updateTaskConfig(form.value)
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

const toggleActive = async () => {
  try {
   const res = await userApi.updateTaskActive({ is_active: isActive.value })
    isActive.value = res.data.is_active
    ElMessage.success(isActive.value ? '已启用' : '已停用')
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

const triggerTask = async () => {
  try {
    await userApi.triggerTask()
    ElMessage.success('打卡任务已触发')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '触发失败')
  }
}
</script>

<template>
  <div v-loading="loading">
    <h2 style="margin-bottom:24px">打卡配置</h2>

    <el-alert type="info" :closable="false" style="margin-bottom:24px">
      提示：如不填写以下配置，将使用管理员设置的默认打卡配置
    </el-alert>

    <el-card>
      <el-form label-width="100px">
        <el-form-item label="输入内容">
          <el-input v-model="form.input_text" placeholder="留空使用默认配置" />
        </el-form-item>
        <el-form-item label="纬度">
      <el-input-number
        v-model="form.latitude"
        :precision="7"
        :step="0.0001"
        :max="90"
        :min="-90"
        placeholder="请输入纬度"
      />
    </el-form-item>
    <el-form-item label="经度">
      <el-input-number
        v-model="form.longitude"
        :precision="7"
        :step="0.0001"
        :max="180"
        :min="-180"
        placeholder="请输入经度"
      />
    </el-form-item>
        <el-form-item label="打卡时间">
          <el-input v-model="form.cron_schedule" placeholder="格式如 08:30，留空使用默认" />
        </el-form-item>
        <el-form-item label="启用状态">
          <el-switch v-model="isActive" @change="toggleActive" />
          <span style="margin-left:8px;color:#909399">{{ isActive ? '已启用' : '未启用' }}</span>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="saveConfig" :loading="saving">保存配置</el-button>
          <el-button @click="triggerTask">立即打卡</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>
