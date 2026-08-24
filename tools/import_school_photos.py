#!/usr/bin/env python3
"""Convert a school's dropped-in photos to web-ready webp.

The founder intake gives us phone photos: multi-megabyte JPEGs with names like
``IMG_20251015_152807 - Pavanar Thamizh Palli.jpg``. Saran drops them into
``html/assets/schools/<slug>/`` and runs this. It produces:

    hero.webp     the detail page cover
    g01.webp ...  the gallery, in filename order (which is date order in practice)

Three things this does that a manual convert forgets:

* **Strips EXIF.** Phone photos of a school carry GPS coordinates. Re-encoding
  drops the metadata entirely.
* **Applies EXIF orientation first.** Stripping metadata from a photo that was
  relying on an orientation tag leaves it lying on its side.
* **Deletes the originals.** ``html/assets/`` is committed to git and copied
  wholesale into ``dist/``, so a stray 5 MB JPEG is both a repo commit and a
  deployed file. Originals live in Drive; that is the archive.

Usage::

    python tools/import_school_photos.py pallikaranai --hero IMG_20251015_152807
    python tools/import_school_photos.py pallikaranai --hero IMG_2025 --dry-run

It prints the ``hero`` and ``gallery`` JSON to paste into schools.json. It does
not write schools.json itself: captions are written by hand after looking at
the photos, and a tool that rewrote the block would keep clobbering them.
"""

import argparse
import json
import os
import sys

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Pillow is required:  pip install pillow")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHOOLS_DIR = os.path.join(REPO, "html", "assets", "schools")
SOURCE_EXT = {".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"}
# Cap the LONG edge, not the width. Founders send a mix of orientations, and a
# portrait photo capped only on width stays 1920px tall for no benefit.
MAX_EDGE = 1200
QUALITY = 80


def convert(src, dst, dry_run=False):
    """Re-encode one image to webp at MAX_EDGE, orientation applied, EXIF gone."""
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)      # bake rotation in before dropping EXIF
        im = im.convert("RGB")
        before = im.size
        im.thumbnail((MAX_EDGE, MAX_EDGE))
        if not dry_run:
            im.save(dst, "WEBP", quality=QUALITY)   # re-encode: no EXIF carried over
        after = im.size
    src_kb = os.path.getsize(src) // 1024
    dst_kb = (os.path.getsize(dst) // 1024) if (not dry_run and os.path.exists(dst)) else 0
    print(f"  {os.path.basename(src)}\n"
          f"      -> {os.path.basename(dst)}  "
          f"{before[0]}x{before[1]} -> {after[0]}x{after[1]}, {src_kb} KB -> {dst_kb} KB")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", help="school slug, matching html/data/schools.json")
    ap.add_argument("--hero", default=None,
                    help="substring of the filename to use as the cover photo "
                         "(default: the first file in sort order)")
    ap.add_argument("--dry-run", action="store_true",
                    help="report what would happen, write and delete nothing")
    ap.add_argument("--keep-originals", action="store_true",
                    help="do not delete the source files after converting")
    args = ap.parse_args()

    folder = os.path.join(SCHOOLS_DIR, args.slug)
    if not os.path.isdir(folder):
        sys.exit(f"No such folder: {folder}")

    sources = sorted(f for f in os.listdir(folder)
                     if os.path.splitext(f)[1] in SOURCE_EXT)
    if not sources:
        sys.exit(f"No source images in {folder}")

    hero = None
    if args.hero:
        matches = [f for f in sources if args.hero in f]
        if len(matches) != 1:
            sys.exit(f"--hero {args.hero!r} matched {len(matches)} files; need exactly 1.\n"
                     + "\n".join("  " + f for f in (matches or sources)))
        hero = matches[0]
    else:
        hero = sources[0]
    gallery_sources = [f for f in sources if f != hero]

    if len(gallery_sources) > 10:
        sys.exit(f"{len(gallery_sources)} gallery photos; the schema allows at most 10. "
                 "Remove some from the folder first.")

    print(f"{args.slug}: {len(sources)} source images"
          f"{'  (DRY RUN)' if args.dry_run else ''}\n")
    print("hero:")
    convert(os.path.join(folder, hero), os.path.join(folder, "hero.webp"), args.dry_run)
    print("gallery:")
    gallery = []
    for i, name in enumerate(gallery_sources, start=1):
        out = f"g{i:02d}.webp"
        convert(os.path.join(folder, name), os.path.join(folder, out), args.dry_run)
        gallery.append({"file": out, "caption_ta": None, "caption_en": None})

    if not args.dry_run and not args.keep_originals:
        for name in sources:
            os.remove(os.path.join(folder, name))
        print(f"\nDeleted {len(sources)} originals (the archive is Drive, not this repo).")

    print("\nPaste into the record for this school in html/data/schools.json,\n"
          "then write real captions in both languages:\n")
    print(json.dumps({"hero": f"/assets/schools/{args.slug}/hero.webp",
                      "gallery": gallery}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
