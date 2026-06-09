from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store
from resources import ResourceManager

import os
from pathlib import Path
from jinja2 import Template, Environment, FileSystemLoader, select_autoescape
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import aio_pika
from fastapi import WebSocket, WebSocketDisconnect
from ws_connection_manager import ws_connection_manager
from starlette.websockets import WebSocketState


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_platform_auth_package_mayson_auth_magic_verify(
    request: Request,
    db: Session,
    resources: ResourceManager,
    token: str,
):

    # hash incoming magic link token

    try:
        import hashlib
        from datetime import datetime

        # param_obj = dict(request.query_params)
        # token = param_obj.get("token")
        param_obj = token

        if not token:
            raise HTTPException(status_code=400, detail="Magic link token is required.")

        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        now = datetime.utcnow()
        login_status = "Login initiated"
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.MaysonPlatformAuthMagicLink)
    query = query.filter(
        and_(models.MaysonPlatformAuthMagicLink.token_hash == token_hash)
    )
    has_magic_link = query.count() > 0

    if not has_magic_link:

        raise HTTPException(status_code=401, detail="Invalid magic link.")
    else:
        pass

    query = db.query(models.MaysonPlatformAuthMagicLink)
    query = query.filter(
        and_(models.MaysonPlatformAuthMagicLink.token_hash == token_hash)
    )

    query = query.order_by(models.MaysonPlatformAuthMagicLink.created_at.desc())

    query = query.limit(1)

    magic_links = query.all()
    magic_links = (
        [new_data.to_dict() for new_data in magic_links] if magic_links else magic_links
    )

    # validate magic link

    try:
        from datetime import datetime

        latest_magic_link = magic_links[0] if magic_links else {}
        if not latest_magic_link:
            raise HTTPException(status_code=401, detail="Invalid magic link.")

        is_used_value = latest_magic_link.get("is_used")
        if is_used_value is True or str(is_used_value).lower() == "true":
            raise HTTPException(
                status_code=401, detail="Magic link has already been used."
            )

        expires_at_value = latest_magic_link.get("expires_at")
        if isinstance(expires_at_value, str):
            expires_at_value = datetime.fromisoformat(
                expires_at_value.replace("Z", "+00:00")
            ).replace(tzinfo=None)

        if expires_at_value and expires_at_value < now:
            raise HTTPException(status_code=401, detail="Magic link has expired.")

        user_identity = latest_magic_link.get("email")
        if not user_identity:
            raise HTTPException(
                status_code=401, detail="Magic link user identity is missing."
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.MaysonPlatformAuth)
    query = query.filter(and_(models.MaysonPlatformAuth.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    # convert date/time to strings

    try:
        from datetime import date, datetime, time

        for key, value in user_record.items():
            if isinstance(value, (datetime, date, time)):
                user_record[key] = value.isoformat()
            else:
                user_record[key] = value
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt
    from datetime import timezone

    secret_key = """ZLbDLcPuv1H3xaMtyzG4jFoa_BszfEYvzt_CPW-YJO4="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 604800),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    query = db.query(models.MaysonPlatformAuthMagicLink)
    query = query.filter(
        and_(models.MaysonPlatformAuthMagicLink.token_hash == token_hash)
    )
    updated_magic_link = query.first()

    if updated_magic_link:
        for key, value in {"is_used": True}.items():
            setattr(updated_magic_link, key, value)

        db.commit()

        db.refresh(updated_magic_link)

        updated_magic_link = (
            updated_magic_link.to_dict()
            if hasattr(updated_magic_link, "to_dict")
            else vars(updated_magic_link)
        )

    # redirect to deployed web app

    try:
        login_status = "Login successful"
        final_url = f"http://local.backstract.io/us-east-2-backstractelb-183cd7-coll-6d16d6c57a0444dfa38f306d828a2c0f/auth/callback?token={generated_jwt}&login_status={login_status}"
        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def post_platform_auth_package_mayson_auth_magic_email_login(
    request: Request,
    db: Session,
    resources: ResourceManager,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthMagicEmailLogin,
):
    email: str = raw_data.email

    # generate magic link token

    try:
        import hashlib
        import secrets
        from datetime import datetime, timedelta

        login_status = "Login initiated"
        magic_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(magic_token.encode("utf-8")).hexdigest()
        created_at = datetime.utcnow()
        expires_at = created_at + timedelta(minutes=15)
        deployed_web_app_url = "http://local.backstract.io/us-east-2-backstractelb-183cd7-coll-6d16d6c57a0444dfa38f306d828a2c0f".rstrip(
            "/"
        ) or str(
            request.base_url
        ).rstrip(
            "/"
        )
        magic_link = f"{deployed_web_app_url}/api/platform_auth_package/mayson/auth/magic/verify?token={magic_token}"
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    msg = MIMEMultipart()
    msg["From"] = "ranapavitar14@gmail.com"
    msg["To"] = raw_data.email
    msg["Subject"] = "Mayson Magic Link Login"
    jinja_env = Environment(
        loader=FileSystemLoader("templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = jinja_env.get_template("magic_link.html")
    body = template.render(magic_link=magic_link)
    msg.attach(MIMEText(body, "html"))
    server = smtplib.SMTP(
        os.getenv("key_296b424778c14dfb821f896ee57ed96e"),
        os.getenv("key_296b424778c14dfb821f896ee57ed96e"),
    )
    server.starttls()
    server.login(
        os.getenv("key_429334a3036b4ac9b31705276fa491f4"),
        os.getenv("key_429334a3036b4ac9b31705276fa491f4"),
    )
    server.sendmail("ranapavitar14@gmail.com", raw_data.email, msg.as_string())
    server.quit()

    record_to_be_added = {
        "email": email,
        "is_used": False,
        "created_at": created_at,
        "expires_at": expires_at,
        "token_hash": token_hash,
    }
    new_mayson_platform_auth_magic_link = models.MaysonPlatformAuthMagicLink(
        **record_to_be_added
    )
    db.add(new_mayson_platform_auth_magic_link)
    db.commit()
    db.refresh(new_mayson_platform_auth_magic_link)
    post_magic_link = new_mayson_platform_auth_magic_link.to_dict()

    gen_pass: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    generated_pass = md5_crypt.hash(gen_pass)

    query = db.query(models.MaysonPlatformAuth)
    query = query.filter(and_(models.MaysonPlatformAuth.email == email))
    has_a_record_already = query.count() > 0

    if has_a_record_already:
        pass

    else:

        record_to_be_added = {"email": email, "password": generated_pass}
        new_mayson_platform_auth = models.MaysonPlatformAuth(**record_to_be_added)
        db.add(new_mayson_platform_auth)
        db.commit()
        db.refresh(new_mayson_platform_auth)
        post_user = new_mayson_platform_auth.to_dict()

    login_status = "Magic link sent. Please check your email."

    res = {
        "status": 200,
        "message": "Magic link sent",
        "data": {"login_status": login_status},
    }
    return res


async def post_job(
    request: Request,
    db: Session,
    resources: ResourceManager,
    raw_data: schemas.PostJob,
):
    userid: Union[int, float] = raw_data.userid
    key: str = raw_data.key
    password: str = raw_data.password
    email: str = raw_data.email
    phone: str = raw_data.phone
    datetime: str = raw_data.datetime

    # Job Create - push payload to queue (credentials from resource or env)
    import os
    import json
    import logging

    logger = logging.getLogger(__name__)
    try:

        _queue_env_prefix = "QUEUE_resource_queue_61e93b7231ce4093a3ed7c30c19b60a6_"
        if os.getenv(_queue_env_prefix + "HOST"):
            logger.info(
                f"[JOB_QUEUE_RUNTIME] Using queue credentials from env for resource_id='resource_queue_61e93b7231ce4093a3ed7c30c19b60a6'"
            )
            mq_host = os.getenv(_queue_env_prefix + "HOST")
            mq_port = int(os.getenv(_queue_env_prefix + "PORT", "5672"))
            mq_username = os.getenv(_queue_env_prefix + "USERNAME", "guest")
            mq_password = os.getenv(_queue_env_prefix + "PASSWORD", "guest")
            mq_vhost = os.getenv(_queue_env_prefix + "VHOST", "/")
            mq_ssl = os.getenv(_queue_env_prefix + "SSL", "false").lower() == "true"
        else:
            logger.info(
                f"[JOB_QUEUE_RUNTIME] Fetching queue credentials for resource_id='resource_queue_61e93b7231ce4093a3ed7c30c19b60a6'"
            )
            mq_resource_info = resources.get_resource_by_alias(
                "resource_queue_61e93b7231ce4093a3ed7c30c19b60a6"
            )
            mq_credentials = mq_resource_info["credentials"]
            logger.info(
                f"[JOB_QUEUE_RUNTIME] Resource info: is_platform_provisioned={mq_resource_info.get('is_platform_provisioned')}"
            )
            logger.info(
                f"[JOB_QUEUE_RUNTIME] Credentials keys present: {list(mq_credentials.keys()) if mq_credentials else 'NO_CREDENTIALS'}"
            )
            if not mq_credentials or not mq_credentials.get("host"):
                raise RuntimeError(
                    "Missing queue credentials for resource_id='resource_queue_61e93b7231ce4093a3ed7c30c19b60a6'"
                )
            mq_host = mq_credentials["host"]
            mq_port = int(mq_credentials.get("port", 5672))
            mq_username = mq_credentials.get(
                "username", mq_credentials.get("user", "guest")
            )
            mq_password = mq_credentials.get("password", "guest")
            mq_vhost = mq_credentials.get("vhost", "/")
            mq_ssl = mq_credentials.get("ssl", False)
        logger.info(
            f"[JOB_QUEUE_RUNTIME] Using credentials: host={mq_host}, port={mq_port}, username={mq_username}, vhost={mq_vhost}, ssl={mq_ssl}"
        )

        # Use amqps:// protocol for SSL connections
        mq_protocol = "amqps" if mq_ssl else "amqp"
        # Strip leading slash from vhost (CloudAMQP vhosts like '/pcrbjpql' should become 'pcrbjpql')
        import urllib.parse

        mq_vhost_clean = mq_vhost.lstrip("/") if mq_vhost else ""
        mq_vhost_encoded = urllib.parse.quote(mq_vhost_clean, safe="")
        mq_url = f"{mq_protocol}://{mq_username}:{mq_password}@{mq_host}:{mq_port}/{mq_vhost_encoded}"
        mq_url_masked = (
            f"{mq_protocol}://{mq_username}:***@{mq_host}:{mq_port}/{mq_vhost_encoded}"
        )
        logger.info(f"[JOB_QUEUE_RUNTIME] Connecting to: {mq_url_masked}")
        import aio_pika
        import ssl as ssl_module

        # Create SSL context for amqps:// connections
        if mq_ssl:
            ssl_context = ssl_module.create_default_context()
            # For production, you should verify certificates. For CloudAMQP and similar services, default context works.
            logger.info(
                f"[JOB_QUEUE_RUNTIME] Using SSL/TLS connection with certificate verification"
            )
            mq_connection = await aio_pika.connect_robust(
                mq_url, ssl_context=ssl_context
            )
        else:
            mq_connection = await aio_pika.connect_robust(mq_url)
        async with mq_connection:
            mq_channel = await mq_connection.channel()
            mq_queue = await mq_channel.declare_queue(
                "queue_resource_queue_61e93b7231ce4093a3ed7c30c19b60a6", durable=True
            )
            # Payload: built from payloadFields with correct types, or single form param (legacy)

            payload_value = {
                "userid": int(userid),
                "key": key,
                "email": email,
                "phone": phone,
                "password": password,
                "datetime": datetime,
            }

            await mq_channel.default_exchange.publish(
                aio_pika.Message(
                    json.dumps(payload_value).encode(),
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                ),
                routing_key="queue_resource_queue_61e93b7231ce4093a3ed7c30c19b60a6",
            )
        returnnnn = {
            "success": True,
            "job_name": "lalala",
            "queue": "queue_resource_queue_61e93b7231ce4093a3ed7c30c19b60a6",
        }
    except Exception as e:
        returnnnn = {
            "success": False,
            "error": str(e),
            "job_name": "lalala",
            "queue": "queue_resource_queue_61e93b7231ce4093a3ed7c30c19b60a6",
        }

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"retunnn": returnnnn},
    }
    return res


async def websocket_ws_chat(websocket: WebSocket, client_id: str):

    await ws_connection_manager.connect(websocket, client_id)
    try:
        # on_connect

        anouncement = "person joined :" + " " + client_id

        await ws_connection_manager.broadcast(anouncement, send_method="send_text")
        # on_message
        while True:

            usermessagerecieved = await ws_connection_manager.receive_text(client_id)

            returmessageacounce = (
                "user :"
                + " "
                + client_id
                + " "
                + "is saying :"
                + " "
                + usermessagerecieved
            )

            await ws_connection_manager.broadcast(
                returmessageacounce,
                send_method="send_text",
                filter_clients=[client_id],
                filter_type="exclude",
            )
    except WebSocketDisconnect:
        pass
    finally:
        ws_connection_manager.disconnect(client_id)

    res = {}
    return res
