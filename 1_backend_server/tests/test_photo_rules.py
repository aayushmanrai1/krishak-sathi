import base64
import pytest
from app.photo_rules import MAX_BYTES, PhotoError, decode_photo

JPEG = b"\xff\xd8\xff\xe0" + b"x" * 400


def b64(b):
    return base64.b64encode(b).decode()


def test_valid_jpeg():
    assert decode_photo(b64(JPEG)) == JPEG


@pytest.mark.parametrize("bad", ["not base64 !!", b64(b"\x89PNG" + b"x" * 400), b64(b"\xff\xd8\xff"), b64(JPEG + b"x" * MAX_BYTES)])
def test_rejected(bad):
    with pytest.raises(PhotoError):
        decode_photo(bad)
