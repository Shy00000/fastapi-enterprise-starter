from datetime import datetime,timedelta,timezone
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from models.users import User, UserToken
from schemas.users import UserRequest, UserUpdateRequest
from utils import security
import uuid
from datetime import datetime, timezone
from fastapi import HTTPException

# 根据用户名查询数据库



async def get_user_by_username( db: AsyncSession,username: str):
    query = select(User).where(User.username == username)
    result = await db.execute(query)
    return result.scalar_one_or_none()



# 创建用户
async def create_user(db: AsyncSession, user_data:UserRequest):
    # 先密码加密处理 add
    hashed_password = security.get_hash_password(user_data.password)
    user = User(username=user_data.username, password=hashed_password)
    db.add(user)
    await db.commit()
    await db.refresh(user)    # 刷新用户数据
    return user



# 生成Token
async def create_token(db: AsyncSession, user_id: int):
    # 1. 生成干净的字符串 token 和过期时间
    token = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    # 2. 去数据库查这个用户有没有之前的记录
    query = select(UserToken).where(UserToken.user_id == user_id)
    result = await db.execute(query)
    user_token = result.scalar_one_or_none()

    # 3. 如果有，就更新；没有，就新建
    if user_token:
        user_token.token = token
        user_token.expires_at = expires_at
    else:
        user_token = UserToken(user_id=user_id, token=token, expires_at=expires_at)
        db.add(user_token)

    await db.commit()

    # 4. 返回干净的字符串
    return token

async def authenticate_user(db: AsyncSession, username: str, password: str):
    user = await get_user_by_username(db, username)
    if not user:
        return None
    if not security.verify_password(password, user.password):
        return None

    return user


# 根据Token查询用户:验证token  查询用户
async def get_user_by_token(db: AsyncSession, token: str):
    # 1. 查 Token
    query = select(UserToken).where(UserToken.token == token)
    result = await db.execute(query)
    db_token = result.scalar_one_or_none()

    # 2. 如果没查到 Token
    if not db_token:
        return None

    # 3. 【工程化核心】用时间戳进行比较，彻底避开时区（aware/naive）的坑！
    # 假设你数据库存的是 UTC 时间，Python 默认读出来是 naive 的。
    # 我们统一把它当作 UTC 时间转换为时间戳，再和当前 UTC 时间戳对比。
    expire_timestamp = db_token.expires_at.replace(tzinfo=timezone.utc).timestamp()
    now_timestamp = datetime.now(timezone.utc).timestamp()

    if expire_timestamp < now_timestamp:
        # Token 过期，直接清理掉数据库里的这条废数据（工程化清理）
        return None

    # 4. 查用户
    user_query = select(User).where(User.id == db_token.user_id)
    user_result = await db.execute(user_query)
    return user_result.scalar_one_or_none()



#更新用户信息:update更新 检查是否命中 获取更新后的用户返回
async def update_user(db: AsyncSession, username: str, user_data: UserUpdateRequest):
    user = await get_user_by_username(db, username)
    if not user:
        return None

    data = user_data.model_dump(exclude_unset=True, exclude_none=True)
    if data:
        for field, value in data.items():
            setattr(user, field, value)
        await db.commit()
        await db.refresh(user)
    return user



#修改密码： 验证旧密码->新密码加密->修改密码
async def change_password(db: AsyncSession, user: User, old_password: str, new_password: str):
    if not security.verify_password(old_password, user.password):
        return False


    hashed_new_pwd = security.get_hash_password(new_password)
    #更新： 由sqlalchemy 接管这个user对象， 确保可以->commit
    # 规避session 过期或关闭导致的不能提交的问题
    user.password = hashed_new_pwd
    await db.commit()
    await db.refresh(user)
    return True
