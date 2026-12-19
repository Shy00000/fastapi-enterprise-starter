from models.users import ReceivedData, User
from utils.auth import get_current_user
from fastapi import APIRouter, Depends
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status
from schemas.users import UserRequest, UserAuthResponse, UserInfoResponse, UserUpdateRequest, UserChangePasswordRequest, DataReceiveRequest
from config.db_config import get_db
from crud import users
from utils.response import seccess_response
from news_cache import set_cache, get_cache
from config.cache_conf import redis_client





router = APIRouter(prefix="/api/user",tags=["users"])




@router.post("/register")
async def register(user_data: UserRequest,db:AsyncSession = Depends(get_db)):    # 用户信息和db
    # 注册逻辑: 验证用户是否存在 创建用户 生成token 响应结果
    existing_user = await users.get_user_by_username(db, user_data.username)
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户已存在")
    user = await users.create_user(db, user_data)
    token = await users.create_token(db, user.id)
    # return {
    #   "code": 200,
    #   "message": "注册成功",
    #   "data": {
    #     "token": token,
    #     "userInfo": {
    #       "id": user.id,
    #       "username": user.username,
    #       "bio": user.bio,
    #       "avatar": user.avatar
    #     }
    #   }
    # }
    response_data = UserAuthResponse(token=token, user_info=UserInfoResponse.model_validate(user))
    return seccess_response(message="注册成功", data=response_data)




@router.post("/login")
async def login(user_data: UserRequest,db:AsyncSession = Depends(get_db)):
    # 登录逻辑: 验证用户 是否存在 验证密码 生成token 响应结果
    user = await users.authenticate_user(db, user_data.username, user_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    token = await users.create_token(db, user.id)
    response_data = UserAuthResponse(token=token, user_info=UserInfoResponse.model_validate(user))
    return seccess_response(message="登录成功", data=response_data)


# 查 token 查用户  封装crud 方法, 功能整合成一个函数工具 路由导入使用  依赖注入

@router.get("/info")
async def get_user_info(user: User = Depends(get_current_user)):
    return seccess_response(message="获取用户信息成功",data="UserInfoResponse.model_validate(user)")




# 修改用户信息: 验证token 更新 响应结果
#参数：用户输入的 + 验证token的 + db（调用更新的方法）
@router.put("/update")
async def update_user_info(user_data: UserUpdateRequest,
                           user: User = Depends(get_current_user),
                           db: AsyncSession = Depends(get_db)):
    updated_user = await users.update_user(db, user.username, user_data)
    if not updated_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")
    return seccess_response(message="更新用户信息成功", data=UserInfoResponse.model_validate(updated_user))




@router.put("/password")
async def update_password(
        password_data: UserChangePasswordRequest,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    res_changa_pwd= await users.change_password(db, user, password_data.old_password, password_data.new_password)
    if not res_changa_pwd:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=" 修改密码失败, 请稍后再试")
    return seccess_response(message="修改密码成功")


common_router = APIRouter(tags=["common"])


@common_router.post("/api/data")
async def receive_data(
        data: DataReceiveRequest,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    record = ReceivedData(
        data_type=data.data_type,
        payload=data.payload,
        user_id=user.id
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return seccess_response(message="数据接收并保存成功", data={
        "id": record.id,
        "data_type": record.data_type,
        "payload": record.payload,
        "user_id": record.user_id,
        "created_at": record.created_at
    })


@common_router.get("/test-cache")
async def test_cache():
    cached = await get_cache("test_cache_key")
    if cached:
        return {"msg": "来自 Redis 缓存", "data": cached}

    fake_data = {"id": 1, "title": "新闻标题"}
    await set_cache("test_cache_key", fake_data, expire=10)
    return {"msg": "来自 MySQL，已存入缓存", "data": fake_data}


@common_router.get("/test-redis")
async def test_redis():
    await redis_client.set("test_redis_key", "hello")
    val = await redis_client.get("test_redis_key")
    return {"value": val}



