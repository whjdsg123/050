import os
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
from PIL import Image, ImageFile

from config import config

ImageFile.LOAD_TRUNCATED_IMAGES = True


def check_image_extension(filename: str, allowed_extensions: Optional[list] = None) -> bool:
    if allowed_extensions is None:
        allowed_extensions = config.api.allowed_extensions

    ext = Path(filename).suffix.lower().lstrip('.')
    return ext in allowed_extensions


def resize_image(
    image: Image.Image,
    max_size: Tuple[int, int] = (1024, 1024),
    resample: int = Image.LANCZOS,
) -> Image.Image:
    image.thumbnail(max_size, resample)
    return image


def convert_to_rgb(image: Image.Image) -> Image.Image:
    if image.mode == 'RGBA':
        background = Image.new('RGB', image.size, (255, 255, 255))
        background.paste(image, mask=image.split()[3])
        return background
    elif image.mode != 'RGB':
        return image.convert('RGB')
    return image


def get_image_info(image_path: str) -> Dict[str, Any]:
    with Image.open(image_path) as img:
        return {
            "size": img.size,
            "mode": img.mode,
            "format": img.format,
            "width": img.width,
            "height": img.height,
        }


def save_image(
    image: Image.Image,
    output_path: str,
    quality: int = 95,
    optimize: bool = True,
):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if image.mode in ('RGBA', 'LA') or (image.mode == 'P' and 'transparency' in image.info):
        image = convert_to_rgb(image)

    image.save(
        output_path,
        quality=quality,
        optimize=optimize,
    )


def validate_and_load_image(
    image_path: str,
    max_size: Optional[int] = None,
) -> Tuple[bool, Optional[Image.Image], Optional[str]]:
    try:
        if not Path(image_path).exists():
            return False, None, f"文件不存在: {image_path}"

        if not check_image_extension(image_path):
            return False, None, f"不支持的图像格式: {image_path}"

        with Image.open(image_path) as img:
            img = convert_to_rgb(img)

            if max_size:
                img = resize_image(img, (max_size, max_size))

            return True, img, None

    except Exception as e:
        return False, None, f"图像加载失败: {str(e)}"
