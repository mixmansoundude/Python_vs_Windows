"""
HEIC to JPG converter
---------------------
Drag one or more .heic photos (or a folder full of them) onto this script.
A .jpg copy is saved next to each original. The originals are not changed.

Setup (one time):
    pip install pillow pillow-heif
"""

import sys
from pathlib import Path

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()

JPG_QUALITY = 92
HEIC_EXTENSIONS = {".heic", ".heif"}


def find_photos(arguments):
    """Turn the dropped files and folders into a flat list of HEIC photos."""
    photos = []
    for argument in arguments:
        path = Path(argument)
        if path.is_dir():
            photos.extend(sorted(p for p in path.iterdir() if p.suffix.lower() in HEIC_EXTENSIONS))
        elif path.suffix.lower() in HEIC_EXTENSIONS:
            photos.append(path)
        else:
            print(f"Skipping (not a HEIC file): {path.name}")
    return photos


def convert(photo):
    """Save one photo as a JPG next to the original and return the new path."""
    target = photo.with_suffix(".jpg")
    with Image.open(photo) as image:
        exif = image.info.get("exif")
        image = ImageOps.exif_transpose(image).convert("RGB")
        options = {"quality": JPG_QUALITY}
        if exif:
            options["exif"] = exif
        image.save(target, "JPEG", **options)
    return target


def main():
    if len(sys.argv) < 2:
        print("How to use: drag one or more HEIC photos onto this file.")
        input("\nPress Enter to close...")
        return

    photos = find_photos(sys.argv[1:])
    if not photos:
        print("No HEIC photos found.")
        input("\nPress Enter to close...")
        return

    converted = 0
    for photo in photos:
        try:
            target = convert(photo)
            print(f"Converted: {photo.name} -> {target.name}")
            converted += 1
        except Exception as error:
            print(f"Failed: {photo.name} ({error})")

    print(f"\nDone. {converted} of {len(photos)} photo(s) converted.")
    input("\nPress Enter to close...")


if __name__ == "__main__":
    main()
