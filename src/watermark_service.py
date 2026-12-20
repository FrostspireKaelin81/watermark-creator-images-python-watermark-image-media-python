from __future__ import annotations

import os
import time
import base64
from dataclasses import dataclass
from typing import Any, Callable

import requests


@dataclass(frozen=True)
class CreatorImage:
    creator_id: str
    filename: str
    image_bytes: bytes


@dataclass(frozen=True)
class PublishedImage:
    creator_id: str
    object_key: str
    delivery_url: str


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, request: Callable[..., requests.Response] | None = None) -> None:
        self.api_key = api_key
        self.request = request or requests.request
        base_url="https://api.infrai.cc/v1"
        self.base_url = base_url

    def _call(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        for attempt in range(3):
            response = self.request(method=method, url=f"{self.base_url}{path}", headers=headers, **kwargs)
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                code = str(error.get("code", "REQUEST_REJECTED"))
                if response.status_code == 429 and attempt < 2:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(code, error, response.status_code)
            return envelope
        raise InfraiError("REQUEST_REJECTED", {}, 429)

    def create_bucket(self, name: str) -> dict[str, Any]:
        return self._call("POST", "/storage/bucket/create", json={"name": name})

    def upload_image(self, image: CreatorImage) -> dict[str, Any]:
        return self._call(
            "POST",
            "/image/upload",
            json={
                "file": base64.b64encode(image.image_bytes).decode("ascii"),
                "filename": image.filename,
            },
        )

    def watermark_image(self, image_reference: Any, text: str) -> dict[str, Any]:
        return self._call(
            "POST",
            "/image/watermark",
            json={"image": image_reference, "text": text, "position": "bottom_right", "opacity": 0.8},
        )

    def presign_object(self, bucket: str, key: str, op: str = "get") -> dict[str, Any]:
        return self._call(
            "POST",
            f"/storage/object/presign/{bucket}/{key}",
            json={"op": op, "expires_seconds": 3600},
        )


def publish_creator_image(client: InfraiClient, image: CreatorImage, bucket: str) -> PublishedImage:
    client.create_bucket(bucket)
    uploaded = client.upload_image(image)
    uploaded_data = uploaded.get("data")
    if isinstance(uploaded_data, dict):
        image_id = uploaded_data.get("image_id")
        image_reference = {"image_id": image_id} if image_id else (uploaded_data.get("url") or uploaded_data.get("image"))
    else:
        image_reference = uploaded_data
    watermarked = client.watermark_image(image_reference, f"@{image.creator_id}")
    output_url = watermarked["data"]["url"]
    if output_url.startswith("data:"):
        metadata, encoded = output_url.split(",", 1)
        content_type = metadata[5:].split(";", 1)[0]
        output_bytes = base64.b64decode(encoded, validate=True)
    else:
        output = client.request(method="GET", url=output_url)
        output.raise_for_status()
        output_bytes = output.content
        content_type = output.headers.get("Content-Type", "application/octet-stream")
    object_key = f"{image.creator_id}/{image.filename}"
    upload = client.presign_object(bucket, object_key, op="put")
    stored = client.request(
        method="PUT", url=upload["data"]["url"], data=output_bytes,
        headers={"Content-Type": content_type},
    )
    stored.raise_for_status()
    signed = client.presign_object(bucket, object_key)
    signed_data = signed.get("data")
    delivery_url = signed_data.get("url") if isinstance(signed_data, dict) else signed_data
    return PublishedImage(image.creator_id, object_key, str(delivery_url))


def client_from_environment() -> InfraiClient:
    api_key = os.environ["INFRAI_API_KEY"]
    return InfraiClient(api_key)
