# Suyuan（溯源）

溯源是一个深度研究智能体，可基于网络资料、本地文档或两者结合生成带引用的研究报告。本仓库包含 Python 后端和 Next.js 前端，适合在本地或自己的服务器上部署。

## 主要功能

- 从网络、本地文档或混合数据源开展研究
- 生成简要报告、详细报告和多智能体报告
- 展示研究过程、来源、图片和最终报告
- 支持针对已有报告继续提问
- 支持 PDF、Word 等报告导出方式
- 前端界面和默认输出语言已配置为简体中文

## 项目结构

```text
suyuan/       核心研究流程、检索器、抓取器和提示词
backend/              FastAPI 服务及报告、聊天相关功能
frontend/nextjs/      Next.js 前端
multi_agents/         多智能体研究实现
deep_agents/          深度智能体实验实现
tests/                后端、核心模块和技能测试
terraform/            基础设施配置
main.py               后端启动入口
```

## 环境要求

- Python 3.11 或更高版本
- Node.js 18 或更高版本
- npm
- 可选：Conda、Docker Desktop

## 本地启动

### 1. 创建 Python 环境

推荐使用 Conda 隔离项目依赖：

```powershell
conda create -n ai-search python=3.11 -y
conda activate ai-search
```

### 2. 安装后端依赖

在项目根目录执行：

```powershell
python -m pip install -r requirements.txt
```

依赖只需在首次创建环境或 `requirements.txt` 更新后重新安装，不需要每次启动都执行。

### 3. 配置环境变量

复制示例配置：

```powershell
Copy-Item .env.example .env
```

打开 `.env`，至少配置一个大语言模型密钥和一个搜索服务密钥。例如：

```dotenv
OPENAI_API_KEY=你的密钥
TAVILY_API_KEY=你的密钥
LANGUAGE=Chinese (Simplified)
```

请根据实际使用的模型和搜索服务填写对应配置，不要把包含真实密钥的 `.env` 提交到版本库。

### 4. 启动后端

在项目根目录执行：

```powershell
python -m uvicorn main:app --reload
```

- 后端地址：<http://127.0.0.1:8000>
- 接口文档：<http://127.0.0.1:8000/docs>

根目录的 `main.py` 会加载 `.env`、初始化日志，并导出 `backend.server.app` 中的 FastAPI 应用。`--reload` 适合本地开发，代码变化后会自动重启服务。

### 5. 配置并启动前端

新开一个终端，进入前端目录：

```powershell
cd frontend/nextjs
```

创建 `frontend/nextjs/.env.local`：

```dotenv
NEXT_PUBLIC_SUYUAN_API_URL=http://127.0.0.1:8000
```

首次运行或前端依赖变化后安装依赖：

```powershell
npm install --legacy-peer-deps
```

启动前端：

```powershell
npm run dev
```

浏览器打开 <http://localhost:3000>。以后日常启动只需进入 `frontend/nextjs` 执行 `npm run dev`，不必重复安装依赖。

## Docker 启动

已安装 Docker Desktop 时，可在项目根目录执行：

```powershell
docker compose up --build
```

首次启动或镜像、依赖发生变化时需要构建；后续可使用 `docker compose up`。

## 测试与检查

后端及核心功能测试：

```powershell
python -m pytest tests/
```

前端检查：

```powershell
cd frontend/nextjs
npm run lint
npm run build
```

## 常见问题

### 执行 `npm run dev` 时提示找不到 `package.json`

说明当前目录不正确。请先进入前端目录：

```powershell
cd frontend/nextjs
npm run dev
```

### 前端打开后无法连接后端

确认以下三项：

1. 后端已在 `http://127.0.0.1:8000` 运行。
2. `frontend/nextjs/.env.local` 中的 `NEXT_PUBLIC_SUYUAN_API_URL` 指向该地址。
3. 修改 `.env.local` 后已经重新启动前端。

### 所有回答仍然是英文

确认根目录 `.env` 中包含：

```dotenv
LANGUAGE=Chinese (Simplified)
```

修改后重启后端。该配置控制模型生成内容的语言，前端中文界面本身不负责翻译模型回答。

## 许可证

本项目为私有项目，未公开发布。
