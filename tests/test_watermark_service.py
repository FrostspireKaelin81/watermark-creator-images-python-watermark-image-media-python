from typing import Any

from src.watermark_service import CreatorImage, InfraiClient, publish_creator_image


class FakeResponse:
    def __init__(self, data: Any) -> None:
        self.status_code = 200
        self.headers: dict[str, str] = {}
        self.data = data

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict[str, Any]:
        return {"ok": True, "data": self.data}


def test_creator_image_is_watermarked_and_published() -> None:
    calls: list[tuple[str, str, dict[str, Any]]] = []

    def fake_request(method: str, url: str, **kwargs: Any) -> FakeResponse:
        calls.append((method, url, kwargs))
        if url.endswith("/image/upload"):
            return FakeResponse({"image": "uploaded-image-7"})
        if url.endswith("/image/watermark"):
            return FakeResponse({"url": "data:image/png;base64,V0FURVJNQVJLRUQ="})
        if method == "PUT":
            assert kwargs["data"] == b"WATERMARKED"
            assert kwargs["headers"] == {"Content-Type": "image/png"}
            return FakeResponse({})
        if "/storage/object/presign/" in url:
            return FakeResponse({"url": "https://cdn.example/maya/portrait.jpg"})
        return FakeResponse({"created": True})

    image = CreatorImage("maya", "portrait.jpg", b"JPEG-DATA")
    result = publish_creator_image(InfraiClient("test-key", fake_request), image, "creator-media")

    assert result.object_key == "maya/portrait.jpg"
    assert result.delivery_url == "https://cdn.example/maya/portrait.jpg"
    watermark_call = next(call for call in calls if call[1].endswith("/image/watermark"))
    assert watermark_call[2]["json"] == {
        "image": "uploaded-image-7",
        "text": "@maya",
        "position": "bottom_right",
        "opacity": 0.8,
    }

    assert [call[2]["json"]["op"] for call in calls if "/storage/object/presign/" in call[1]] == ["put", "get"]
    assert next(i for i, call in enumerate(calls) if call[0] == "PUT") < max(i for i, call in enumerate(calls) if "/storage/object/presign/" in call[1])
