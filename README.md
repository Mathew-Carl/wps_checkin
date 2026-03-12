# FastAPI + Vue 项目

本项目包含 FastAPI 后端与 Vue 3 前端，提供用户认证、任务管理、WPS 相关功能等接口与页面。

## 技术栈

- 后端：FastAPI、SQLAlchemy、APScheduler、Redis、Playwright
- 前端：Vue 3、Vite、Vue Router、Pinia、Element Plus
- 数据库：MySQL（通过 `DATABASE_URL` 配置）

## 目录结构

- `backend/`：后端服务
- `frontend/`：前端项目
- `.env.example`：环境变量示例

## 环境要求

- Python 3.10+
- Node.js 20.19+ 或 22.12+
- MySQL 8+
- Redis（本地默认）

## 环境变量配置

复制并修改示例文件：

```bash
copy .env.example .env
```

关键配置说明（完整项见 `.env`）：

- `DATABASE_URL`：MySQL 连接串
- `REDIS_HOST` / `REDIS_PORT` / `REDIS_DB` / `REDIS_PASSWORD`
- `ADMIN_EMAIL` / `ADMIN_PASSWORD`：启动时自动创建管理员
- `SECRET_KEY`：JWT/加密相关密钥

## 后端启动（FastAPI）

安装依赖：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

首次运行 Playwright 需要安装浏览器：

```bash
python -m playwright install
```

启动服务（默认端口 8000）：

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

健康检查：

- `http://localhost:8000/`
- `http://localhost:8000/health`

## 前端启动（Vue 3 + Vite）

进入前端目录并安装依赖：

```bash
cd frontend
npm install
```

启动开发服务器（默认端口 5173）：

```bash
npm run dev
```

## Windows 常见坑

1. **PowerShell 执行策略限制**
   - 报错：`无法加载文件 ... 因为在此系统上禁止运行脚本`
   - 解决：管理员 PowerShell 执行 `Set-ExecutionPolicy RemoteSigned`

2. **venv 激活失败**
   - 使用 `cmd` 请执行：`.venv\Scripts\activate`
   - 使用 `PowerShell` 请执行：`.venv\Scripts\Activate.ps1`

3. **Playwright 安装浏览器失败**
   - 国内网络可能超时，可设置镜像：
     - `set PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright`

4. **MySQL 连接失败**
   - 确认 `DATABASE_URL` 中用户名/密码/端口
   - 确保 MySQL 使用 `utf8mb4` 编码

5. **uvicorn 参数与 Playwright 冲突**
   - 在 Windows 上使用 `uvicorn backend.main:app --reload --port 8080 --loop none` 可能导致 Playwright 无法启动
   - 建议去掉 `--loop none`，或使用默认事件循环

6. **端口被占用**
   - 后端默认 `8000`，前端默认 `5173`，被占用可改端口或结束占用进程

## 常见问题

- **管理员账号如何创建？**
  - 启动时从 `.env` 读取 `ADMIN_EMAIL` 和 `ADMIN_PASSWORD` 自动创建或更新

- **跨域如何处理？**
  - 开发环境后端允许所有跨域（见 `backend/main.py`），生产请改为白名单



该checkin函数参考自[YingmoY/Apparition](https://github.com/YingmoY/Apparition)

