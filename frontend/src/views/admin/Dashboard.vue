<script setup>
import { ref, onMounted } from 'vue'
import { adminApi } from '@/api'

const data = ref({})
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await adminApi.getDashboard()
    data.value = res.data
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div v-loading="loading">
    <h2 style="margin-bottom:24px">仪表盘</h2>
    <el-row :gutter="16">
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-num">{{ data.total_users || 0 }}</div>
            <div class="stat-label">总用户数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-num">{{ data.total_tasks || 0 }}</div>
            <div class="stat-label">总任务数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-num">{{ data.enabled_tasks || 0 }}</div>
            <div class="stat-label">已启用任务</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-num">{{ data.cookie_ready_tasks || 0 }}</div>
            <div class="stat-label">Cookie就绪</div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    <el-card style="margin-top:24px">
      <h3 style="margin-bottom:16px">默认打卡配置</h3>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="默认纬度">{{ data.global_latitude }}</el-descriptions-item>
        <el-descriptions-item label="默认经度">{{ data.global_longitude }}</el-descriptions-item>
        <el-descriptions-item label="默认打卡时间">{{ data.global_checktime }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<style scoped>
.stat-card { text-align: center; padding: 20px 0; }
.stat-num { font-size: 32px; font-weight: bold; color: #409EFF; }
.stat-label { color: #909399; margin-top: 8px; }
</style>
