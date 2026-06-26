from __future__ import annotations

import base64
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path


class ObjectStorage:
    """Small storage boundary that can later be replaced by S3/R2/Supabase Storage."""

    def save_image(self, data_url: str | None, namespace: str) -> str | None:
        raise NotImplementedError


def decode_image(data_url: str | None) -> tuple[bytes, str, str] | None:
    if not data_url:
        return None
    match = re.fullmatch(r"data:image/(jpeg|png|webp);base64,(.+)", data_url, re.DOTALL)
    if not match:
        raise ValueError("仅支持 JPG、PNG 或 WebP 图片")
    extension = {"jpeg": "jpg", "png": "png", "webp": "webp"}[match.group(1)]
    content = base64.b64decode(match.group(2), validate=True)
    if len(content) > 5 * 1024 * 1024:
        raise ValueError("图片不能超过 5MB")
    return content, extension, f"image/{match.group(1)}"


def object_key(namespace: str, extension: str) -> str:
    safe_namespace = re.sub(r"[^a-z0-9_-]", "", namespace.lower()) or "misc"
    date_path = datetime.now(timezone.utc).strftime("%Y/%m")
    return f"{safe_namespace}/{date_path}/{uuid.uuid4().hex}.{extension}"


class LocalObjectStorage(ObjectStorage):
    def __init__(self, root: Path, public_prefix: str = "/media"):
        self.root = root
        self.public_prefix = public_prefix.rstrip("/")
        self.root.mkdir(parents=True, exist_ok=True)

    def save_image(self, data_url: str | None, namespace: str) -> str | None:
        decoded = decode_image(data_url)
        if not decoded:
            return None
        content, extension, _ = decoded
        key = object_key(namespace, extension)
        target = self.root / Path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        return f"{self.public_prefix}/{key}"


class R2ObjectStorage(ObjectStorage):
    def __init__(self):
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("使用 Cloudflare R2 前请先安装 boto3：python -m pip install boto3") from exc
        self.bucket = os.environ["LOOPUK_R2_BUCKET"]
        self.public_url = os.environ["LOOPUK_R2_PUBLIC_URL"].rstrip("/")
        self.client = boto3.client(
            service_name="s3",
            endpoint_url=os.environ["LOOPUK_R2_ENDPOINT"],
            aws_access_key_id=os.environ["LOOPUK_R2_ACCESS_KEY_ID"],
            aws_secret_access_key=os.environ["LOOPUK_R2_SECRET_ACCESS_KEY"],
            region_name="auto",
        )

    def save_image(self, data_url: str | None, namespace: str) -> str | None:
        decoded = decode_image(data_url)
        if not decoded:
            return None
        content, extension, content_type = decoded
        key = object_key(namespace, extension)
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content,
            ContentType=content_type,
            CacheControl="public, max-age=31536000, immutable",
        )
        return f"{self.public_url}/{key}"


def create_storage(root: Path) -> ObjectStorage:
    provider = os.getenv("LOOPUK_STORAGE_PROVIDER", "local").lower()
    if provider == "local":
        return LocalObjectStorage(root / "storage" / "objects")
    if provider == "r2":
        return R2ObjectStorage()
    raise RuntimeError(f"Unsupported LOOPUK_STORAGE_PROVIDER={provider}")
