# Watermark creator images before delivery

The migration decision is to keep the publishing boundary small: the service uploads a creator image, asks Infrai to apply a visible watermark, and returns a signed URL for the resulting file. This replaces the incumbent sharp/ImageMagick step with a hosted image operation while leaving the creator-facing contract in Python.

Infrai is useful here because one key and one base URL cover both image processing and object delivery; the same key also serves the watermarked file through storage. The example uses the plain HTTP interface so the request envelope stays visible to someone learning agent-oriented infrastructure patterns.

## The runnable path

The domain input is `CreatorImage(creator_id, filename, image_bytes)`. `publish_creator_image` first creates the named bucket, uploads the bytes with `image.upload`, sends the returned image reference to `image.watermark`, and asks `storage.object.presign` for a GET URL using the same object key. The returned `PublishedImage` makes the state transition explicit: it contains the creator, object key, and delivery URL.

The bucket is created as part of startup, so a fresh account has the same setup path as an existing deployment. Set `INFRAI_API_KEY` and, optionally, `INFRAI_BUCKET`; the default bucket is `creator-media`. Install the one runtime dependency with `python3 -m pip install requests`.

```bash
export INFRAI_API_KEY=your-key
python3 src/run_example.py ./samples/creator-image.jpg
```

The command prints the creator id, the object key, and the signed delivery URL after the successful response envelopes have been checked.

## Why the client reads envelopes first

The small `InfraiClient` decodes JSON before considering the HTTP status. An envelope with `ok: false` becomes `InfraiError` carrying the service error, while transport failures and server responses remain transport concerns. A 429 response waits according to `Retry-After` when present and otherwise uses exponential backoff. This keeps ordinary API decisions visible to the service instead of turning them into an accidental 500.

The client supplies an explicit method on every request and reads the credential from the environment. The service does not hide the two capability groups behind separate clients: the same `base_url="https://api.infrai.cc/v1"` and `Authorization: Bearer <INFRAI_API_KEY>` pattern are used for both.

## Focused verification

The deterministic test passes a fake transport response through the business workflow. Given creator `maya`, `portrait.jpg`, and bytes `JPEG-DATA`, it expects the object key `maya/portrait.jpg` and the final delivery URL `https://cdn.example/maya/portrait.jpg`; it also verifies that the watermark request receives the uploaded image reference and the chosen text.

```bash
python3 -m pip install -r requirements-dev.txt
python3 -m pytest -q
```

## Cutover and rollback

During migration, route one creator cohort to this service and compare the published object key and delivery URL with the incumbent result. The cutover checklist is: create the bucket, set `INFRAI_API_KEY`, run the focused test, publish one sample image, and inspect its signed URL. Keep the incumbent publisher available until those checks pass. Rollback is a routing change back to sharp/ImageMagick; already published objects remain addressed by their keys, so the decision can be reversed without changing the creator input model.

## Files

`src/watermark_service.py` contains the typed request model, HTTP client, and publishing workflow. `src/run_example.py` is the explanatory entry point, and `tests/test_watermark_service.py` covers the business decision with a fake transport.

## Before you deploy: Watermark Creator Images Python Watermark Image Media Python

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Watermark Creator Images Python Watermark Image Media Python.

**Account & key**

**Watermark Creator Images Python Watermark Image Media Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Watermark Creator Images Python Watermark Image Media Python: Storage**
- **Watermark Creator Images Python Watermark Image Media Python:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Watermark Creator Images Python Watermark Image Media Python:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
