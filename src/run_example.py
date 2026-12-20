import os
from pathlib import Path
import sys

from watermark_service import CreatorImage, client_from_environment, publish_creator_image


def main() -> None:
    image_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("samples/creator-image.jpg")
    image = CreatorImage("maya", image_path.name, image_path.read_bytes())
    bucket = os.environ.get("INFRAI_BUCKET", "creator-media")
    result = publish_creator_image(client_from_environment(), image, bucket)
    print(f"creator={result.creator_id}")
    print(f"object_key={result.object_key}")
    print(f"delivery_url={result.delivery_url}")


if __name__ == "__main__":
    main()
