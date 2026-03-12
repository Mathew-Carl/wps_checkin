<script setup>
import { ref, onMounted } from 'vue'
import { userApi } from '@/api'
import { ElMessage } from 'element-plus'

const form = ref({ email: '', nickname: '' })
const loading = ref(true)
const saving = ref(false)

onMounted(async () => {
  try {
    const res = await userApi.getProfile()
    form.value.email = res.data.email
    form.value.nickname = res.data.nickname
  } finally {
    loading.value = false
  }
})

const saveProfile = async () => {
  saving.value = true
  try {
    const data = { nickname: form.value.nickname }
    await userApi.updateProfile(data)
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div v-loading="loading">
    <h2 style="margin-bottom:24px">个人信息</h2>
    <el-card>
      <el-form label-width="100px">
        <el-form-item label="邮箱">
          <el-input v-model="form.email" disabled />
        </el-form-item>
        <el-form-item label="昵称">
          <el-input v-model="form.nickname" placeholder="请输入昵称" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="saveProfile" :loading="saving">保存</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>
