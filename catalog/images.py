from io import BytesIO
from pathlib import PurePosixPath
from uuid import uuid4
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

def validate_uploaded_image(field):
    if field.size > 10 * 1024 * 1024:
        raise ValidationError("图片不得大于 10MB。")
    try:
        with Image.open(field) as image:
            if image.width * image.height > 20_000_000:
                raise ValidationError("图片不得超过 2000 万像素，请缩小后上传。")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValidationError("请上传有效图片。") from exc
    finally:
        field.seek(0)

def optimize_upload(field):
    if field.size > 10 * 1024 * 1024:
        raise ValidationError("图片不得大于 10MB。")
    try:
        with Image.open(field.file) as opened:
            if opened.width * opened.height > 20_000_000:
                raise ValidationError("图片像素过大，请缩小后重试。")
            oriented = ImageOps.exif_transpose(opened)
            rgba = oriented.convert("RGBA")
            image = Image.new("RGB", rgba.size, "white")
            image.paste(rgba, mask=rgba.getchannel("A"))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValidationError("请上传有效的 JPG、PNG 或 WebP 图片。") from exc
    image.thumbnail((1920, 1920), Image.Resampling.LANCZOS)
    output = BytesIO()
    image.save(output, "WEBP", quality=84)
    field.save(f"{uuid4().hex}.webp", ContentFile(output.getvalue()), save=False)
    base = PurePosixPath(field.name)
    for size in (300, 1200, 1920):
        variant = image.copy()
        variant.thumbnail((size, size), Image.Resampling.LANCZOS)
        output = BytesIO()
        variant.save(output, "WEBP", quality=82)
        field.storage.save(str(base.with_name(f"{base.stem}-{size}.webp")), ContentFile(output.getvalue()))

def delete_storage_files(source):
    """删除主图及其 -300/-1200/-1920 派生尺寸，回收后台删除/换图后残留的媒体文件。

    source 可以是 ImageField/FieldFile，也可以是其 name 字符串（signals 从 .values() 取到的形态）。
    """
    if source is None:
        return
    name = getattr(source, "name", source)
    if not name:
        return
    storage = getattr(source, "storage", None) or default_storage
    base = PurePosixPath(str(name))
    names = [str(name)] + [str(base.with_name(f"{base.stem}-{size}.webp")) for size in (300, 1200, 1920)]
    for candidate in names:
        try:
            if storage.exists(candidate):
                storage.delete(candidate)
        except (OSError, ValueError):
            continue


def image_srcset(field):
    if not field:
        return ""
    base = PurePosixPath(field.name)
    candidates = []
    for size in (300, 1200, 1920):
        name = str(base.with_name(f"{base.stem}-{size}.webp"))
        if field.storage.exists(name):
            candidates.append(f"{field.storage.url(name)} {size}w")
    return ", ".join(candidates)
