from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile,Query, Form
from sqlalchemy.orm import Session
from typing import List,Annotated
import service, models, schemas
from fastapi import Query
from database import SessionLocal, engine
from resources import ResourceManager

from middleware.application_middleware import platform_auth_platform_auth_middleware_group_dependency, default_dependency
from fastapi import WebSocket
models.Base.metadata.create_all(bind=engine)

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Global resource manager instance
resource_manager = ResourceManager()

def get_resource_manager():
    return resource_manager

@router.get('/platform_auth_package/mayson/auth/magic/verify')
async def get_platform_auth_package_mayson_auth_magic_verify(request: Request, query: schemas.GetPlatformAuthPackageMaysonAuthMagicVerifyQueryParams = Depends(), db: Session = Depends(get_db), resources: ResourceManager = Depends(get_resource_manager), protected_deps_1: dict = Depends(platform_auth_platform_auth_middleware_group_dependency), protected_deps_2: dict = Depends(default_dependency),  ):
    try:
        return await service.get_platform_auth_package_mayson_auth_magic_verify(request, db, resources, query.token)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

@router.post('/platform_auth_package/mayson/auth/magic/email/login')
async def post_platform_auth_package_mayson_auth_magic_email_login(request: Request, raw_data: schemas.PostPlatformAuthPackageMaysonAuthMagicEmailLogin, db: Session = Depends(get_db), resources: ResourceManager = Depends(get_resource_manager), protected_deps_1: dict = Depends(platform_auth_platform_auth_middleware_group_dependency), protected_deps_2: dict = Depends(default_dependency),  ):
    try:
        return await service.post_platform_auth_package_mayson_auth_magic_email_login(request, db, resources, raw_data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

@router.post('/job')
async def post_job(request: Request, raw_data: schemas.PostJob, db: Session = Depends(get_db), resources: ResourceManager = Depends(get_resource_manager), protected_deps_1: dict = Depends(default_dependency),  ):
    try:
        return await service.post_job(request, db, resources, raw_data)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

@router.websocket('/ws/chat/{client_id}')
async def websocket_ws_chat_with_id(websocket: WebSocket, client_id: str):
    await service.websocket_ws_chat(websocket, client_id)

