<script setup>
import { ref, onMounted } from 'vue'
import { adminApi } from '@/api'
import { ElMessage } from 'element-plus'

const users = ref([])
const loading = ref(true)

const fetchUsers = async () => {
  loading.value = true
  try {
    const res = await adminApi.getUsers()
    users.value = res.data
  } finally {
    loading.value = false
  }
}

const toggleTaskStatus = async (user) => {
  try {
    const nextStatus = !(user.task && user.task.is_active)
    await adminApi.updateUserTaskStatus(user.id, { is_active: nextStatus })
    if (user.task) {
      user.task.is_active = nextStatus
    }
    ElMessage.success('更新成功')
  } catch (e) {
    ElMessage.error('更新失败')
  }
}

onMounted(fetchUsers)
</script>

<template>
  <div>
    <h2 style="margin-bottom:24px">用户管理</h2>
    <el-table :data="users" v-loading="loading" stripe>
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="email" label="邮箱" />
      <el-table-column prop="name" label="名称" />
      <el-table-column label="Cookie状态" width="120">
        <template #default="{ row }">
          <el-tag :type="row.task && row.task.cookie_enable ? 'success' : 'danger'">
            {{ row.task && row.task.cookie_enable ? '正常' : '已过期' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="任务状态" width="120">
        <template #default="{ row }">
          <el-switch
            :model-value="row.task ? row.task.is_active : false"
            :disabled="!row.task"
            @change="() => toggleTaskStatus(row)"
          />
        </template>
      </el-table-column>
      <el-table-column label="定时配置" width="160">
        <template #default="{ row }">
          {{ row.task ? row.task.cron_schedule || '-' : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="最后打卡时间" width="180">
        <template #default="{ row }">
          {{ row.task ? row.task.last_checkin_time || '-' : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="最后打卡结果">
        <template #default="{ row }">
          {{ row.task ? row.task.last_checkin_result || '-' : '-' }}
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>
