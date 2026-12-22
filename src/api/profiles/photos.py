import base64
import io
import logging
import uuid
from contextlib import contextmanager
from pathlib import Path

from django.conf import settings
from PIL import Image, ImageOps

SIDE = 256
QUALITY = 85
MAX_ENCODED_LENGTH = 699052
MAX_UPLOAD_SIDE = 1024
FORMATS = ("JPEG", "PNG", "WEBP")
CONTENT_TYPE = "image/webp"
URL_PREFIX = "/api/v1/profile-photos/"
INTERNAL_PREFIX = "/profile-photo-files/"

logger = logging.getLogger(__name__)


class InvalidPhoto(Exception):
    pass


def to_webp(encoded):
    if not isinstance(encoded, str) or len(encoded) > MAX_ENCODED_LENGTH:
        raise InvalidPhoto
    try:
        raw = base64.b64decode(encoded, validate=True)
        with Image.open(io.BytesIO(raw), formats=FORMATS) as image:
            if max(image.size) > MAX_UPLOAD_SIDE:
                raise InvalidPhoto
            upright = ImageOps.exif_transpose(image).convert("RGBA")
        clean = Image.new("RGBA", (SIDE, SIDE))
        clean.paste(ImageOps.fit(upright, (SIDE, SIDE), Image.Resampling.LANCZOS))
        output = io.BytesIO()
        clean.save(output, "WEBP", quality=QUALITY)
    except Exception as error:
        raise InvalidPhoto from error
    return output.getvalue()


@contextmanager
def stored(content):
    if content is None:
        yield None
        return
    key = uuid.uuid4()
    try:
        _path(key).write_bytes(content)
        yield key
    except BaseException:
        discard(key)
        raise


def discard(key):
    try:
        _path(key).unlink(missing_ok=True)
    except OSError:
        logger.exception("프로필 사진 파일을 지우지 못했습니다: %s", key)


def url_of(key):
    return f"{URL_PREFIX}{key}" if key else None


def internal_path_of(key):
    return f"{INTERNAL_PREFIX}{_name(key)}"


def _name(key):
    return f"{key}.webp"


def _path(key):
    return Path(settings.PROFILE_PHOTO_DIR) / _name(key)
