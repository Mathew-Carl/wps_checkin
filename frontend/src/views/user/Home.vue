<script setup>
import { ref, onMounted } from 'vue'
import { userApi } from '@/api'

const data = ref({})
const loading = ref(true)

onMounted(async () => {
  try {
    const res = await userApi.getHome()
    data.value = res.data
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div v-loading="loading">
    <h2 style="margin-bottom:24px">欢迎使用WPS自动打卡系统</h2>

    <el-row :gutter="16">
      <el-col :span="12">
        <el-card>
          <h3 style="margin-bottom:16px">打卡状态</h3>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="任务状态">
              <el-tag :type="data.is_active ? 'success' : 'info'">
                {{ data.is_active ? '已启用' : '未启用' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="Cookie状态">
              <el-tag :type="data.cookie_enable ? 'success' : 'danger'">
                {{ data.cookie_enable ? '正常' : '已过期' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="打卡时间">{{ data.check_time || '使用默认配置' }}</el-descriptions-item>
            <el-descriptions-item label="今日打卡">
              <el-tag :type="data.is_punched_today ? 'success' : 'warning'">
                {{ data.is_punched_today ? '已完成' : '未完成' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="上次打卡时间">{{ data.last_checkin_time || '暂无' }}</el-descriptions-item>
            <el-descriptions-item label="上次打卡结果">{{ data.last_checkin_result || '暂无' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>

      <el-col :span="12">
        <el-card>
          <h3 style="margin-bottom:16px">打赏支持</h3>
          <div style="display:flex;justify-content:center;gap:20px;padding:20px">
            <div style="text-align:center">
              <img src="/e7650b83a7d3c8b92cdacd15d26f7290.jpg" style="width:150px;height:150px;border-radius:8px;object-fit:contain" />
              <p style="margin-top:8px;color:#666">微信</p>
            </div>
            <div style="text-align:center">
              <img src="/611e130caee9d567378f7713f621da1d.jpg" style="width:150px;height:150px;border-radius:8px;object-fit:contain" />
              <p style="margin-top:8px;color:#666">支付宝</p>
            </div>
            <el-link href="https://dh.20040926.xyz" target="_blank" type="primary">
              官方导航站
            </el-link>
          </div>
          <p style="text-align:center;color:#666">感谢您的支持！</p>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top:16px">
      <h3 style="margin-bottom:16px">友情链接</h3>
      <el-link href="https://wk.20040926.xyz" target="_blank" type="primary">
        小葵花课堂
      </el-link>
    </el-card>
  </div>
</template>
