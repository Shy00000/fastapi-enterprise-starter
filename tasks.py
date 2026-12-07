from celery import Celery

# 1. 实例化 (后续换成你真实的 Redis 地址)
celery_app = Celery(
    'worker',
    broker='redis://localhost:6379/0',
    backend='redis://localhost:6379/0'
)

# 2. 基础配置
celery_app.conf.update(
    timezone='Asia/Shanghai',
    enable_utc=True,
    task_serializer='json',
    result_expires=3600,
)

# 3. 自动扫描任务 (后续新建 tasks 包后，把路径加进来即可)
celery_app.autodiscover_tasks([])

# --- 示例任务 ---
@celery_app.task
def add(x, y):
    return x + y