
# FastAPI Enterprise Starter

基于 FastAPI 的企业级后端项目模板，开箱即用，适合快速搭建生产级 API 服务。

## 项目结构

```text
FastAPI_Enterprise_Starter/
├── config/          # 配置模块（数据库、缓存等）
├── crud/            # 数据库增删改查操作
├── models/          # 数据库模型（ORM）
├── routers/         # 路由层（接口定义）
├── schemas/         # Pydantic 数据校验模型
├── utils/           # 工具模块（认证、异常处理、统一响应等）
├── .env             # 环境变量（已加入 .gitignore，勿上传）
├── main.py          # 应用入口
└── test_main.http   # 接口测试文件



## 核心模块说明

- **config/**：管理数据库（`db_config.py`）与缓存（`cache_conf.py`）配置。
- **crud/**：处理数据库增删改查操作。
- **models/**：定义数据库模型（ORM）。
- **routers/**：定义接口路由。
- **schemas/**：Pydantic 数据校验模型。
- **utils/**：内置 JWT 认证（`auth.py`）、全局异常处理（`exception_handlers.py`）及统一响应封装（`response.py`）。

## 运行步骤

1. 安装依赖：`pip install -r requirements.txt`
2. 启动服务：`uvicorn main:app --reload`

