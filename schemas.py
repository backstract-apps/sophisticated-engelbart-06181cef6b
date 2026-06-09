from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class MaysonPlatformAuth(BaseModel):
    email: Optional[str]=None
    password: Optional[str]=None
    is_verified: Optional[str]=None
    created_at: Optional[datetime.time]=None


class ReadMaysonPlatformAuth(BaseModel):
    email: Optional[str]=None
    password: Optional[str]=None
    is_verified: Optional[str]=None
    created_at: Optional[datetime.time]=None
    class Config:
        from_attributes = True


class MaysonPlatformAuthMagicLink(BaseModel):
    email: Optional[str]=None
    token_hash: Optional[str]=None
    is_used: Optional[bool]=None
    expires_at: Optional[datetime.time]=None
    created_at: Optional[datetime.time]=None


class ReadMaysonPlatformAuthMagicLink(BaseModel):
    email: Optional[str]=None
    token_hash: Optional[str]=None
    is_used: Optional[bool]=None
    expires_at: Optional[datetime.time]=None
    created_at: Optional[datetime.time]=None
    class Config:
        from_attributes = True


class MaysonPlatformAuthOtp(BaseModel):
    email: Optional[str]=None
    otp: Optional[str]=None
    validity: Optional[str]=None
    created_at: Optional[datetime.time]=None


class ReadMaysonPlatformAuthOtp(BaseModel):
    email: Optional[str]=None
    otp: Optional[str]=None
    validity: Optional[str]=None
    created_at: Optional[datetime.time]=None
    class Config:
        from_attributes = True


class MaysonRequestLogger(BaseModel):
    ts_utc: Optional[datetime.time]=None
    method: Optional[str]=None
    path: Optional[str]=None
    status_code: Optional[Union[int, float]]=None
    duration_ms: Optional[float]=None
    client_ip: Optional[str]=None
    user_agent: Optional[str]=None
    content_length: Optional[Union[int, float]]=None
    query_params: Optional[str]=None
    style: Optional[str]=None
    message: Optional[str]=None


class ReadMaysonRequestLogger(BaseModel):
    ts_utc: Optional[datetime.time]=None
    method: Optional[str]=None
    path: Optional[str]=None
    status_code: Optional[Union[int, float]]=None
    duration_ms: Optional[float]=None
    client_ip: Optional[str]=None
    user_agent: Optional[str]=None
    content_length: Optional[Union[int, float]]=None
    query_params: Optional[str]=None
    style: Optional[str]=None
    message: Optional[str]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    phone: Optional[str]=None
    created_at: Optional[datetime.time]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    phone: Optional[str]=None
    created_at: Optional[datetime.time]=None
    class Config:
        from_attributes = True




class PostPlatformAuthPackageMaysonAuthMagicEmailLogin(BaseModel):
    email: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostJob(BaseModel):
    userid: int = Field(...)
    key: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)
    email: str = Field(..., max_length=100)
    phone: str = Field(..., max_length=100)
    datetime: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetPlatformAuthPackageMaysonAuthMagicVerifyQueryParams(BaseModel):
    """Query parameter validation for get_platform_auth_package_mayson_auth_magic_verify"""
    token: Optional[str] = Field(None)

    class Config:
        populate_by_name = True
