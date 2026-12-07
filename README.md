



# FastAPI Enterprise Starter

基于 FastAPI 的企业级后端项目模板，开箱即用，适合快速搭建生产级 API 服务。

## 项目结构
```text
FastAPI_Enterprise_Starter/
├── config/          # 配置模块（数据库、缓存等）
├── crud/            # 数据库增删改查操作
├── models/          # 数据库模型 (ORM)
├── routers/         # 路由层（接口定义）
├── schemas/         # Pydantic 数据校验模型
├── utils/           # 工具模块（认证、异常、统一响应等）
├── .env             # 环境变量（已加入 .gitignore，勿上传）
├── main.py          # 应用入口
└── test_main.http   # 接口测试文件



运行步骤
1. 克隆项目并安装依赖
git clone <你的仓库地址>
cd FastAPI_Enterprise_Starter
pip install -r requirements.txt



2. 配置环境变量
在项目根目录创建.env文件， 添加你的数据库和redis配置

DATABASE_URL=mysql+aiomysql://用户名:密码@localhost:3306/数据库名
REDIS_URL=redis://localhost:6379/0



3. 启动项目
uvicorn main:app --reload


4.Docker 部署
如果本地装了 Docker，请使用以下命令部署
docker-compose up -d

