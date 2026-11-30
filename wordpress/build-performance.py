#!/usr/bin/env python3
"""Build the Azura Performance plugin ZIP from the site's original media."""

import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image


HERE = Path(__file__).resolve().parent
PLUGIN = HERE / "plugin" / "azura-performance"
UPLOADS = "wp-content/uploads/2025/"
HERO_POSTER = "assets/images/azura-hero-poster.jpg"
EARLY_BIRD = UPLOADS + "07/4-fasad-belakang-scaled.jpg"
EARLY_BIRD_VIEW = UPLOADS + "05/A-bird-eye-view-scaled.jpeg"

# Large, single-source photos on the three pages. Use the originals from the site.
PHOTOS = {
    "outdoor-wellness": UPLOADS + "07/Outdoor-view-sunken-sauna-plunge-pool.jpg",
    "villa-render": UPLOADS + "05/3BF3803C-EF2A-4487-A419-EEBC060C26FA-scaled.png",
    "site-plan": UPLOADS + "05/A-Siteplan-scaled.jpeg",
    "villa-interior": UPLOADS + "07/5CB22DDD-4A86-4A0F-B267-B7D756EAC0AC-scaled.png",
    "villa-exterior": UPLOADS + "07/DAB2EFA4-2055-4454-84B3-BD2764A984B8-scaled.png",
    "indoor-outdoor": UPLOADS + "07/seamless_indoor_outdoor-scaled-e1751579621265.jpg",
    "rice-terraces": "assets/images/tabanan-jatiluwih-rice-terraces.jpg",
    "villa-at-night": UPLOADS + "07/2-fasad-malam-2.webp",
    "estate-view": "assets/images/azura-birds-eye-vision.jpg",
    "early-bird-view": EARLY_BIRD_VIEW,
}


def save_photo(source, target, width, quality, aspect=None):
    with Image.open(source) as original:
        image = original.convert("RGB")
        if aspect:
            crop_width = min(image.width, round(image.height * aspect))
            left = (image.width - crop_width) // 2
            image = image.crop((left, 0, left + crop_width, image.height))
        image.thumbnail((width, image.height), Image.Resampling.LANCZOS)
        image.save(target, "WEBP", quality=quality, method=6)
    return target.name


def encode_video(source, target, video_filter, quality, peak_rate, audio=False):
    args = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
        "-map", "0:v:0", "-vf", video_filter, "-c:v", "libx264", "-preset", "slow",
        "-crf", str(quality), "-maxrate", f"{peak_rate}k", "-bufsize", f"{2 * peak_rate}k",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    ]
    if audio:
        args += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "80k"]
    else:
        args += ["-an"]
    subprocess.run([*args, str(target)], check=True)
    return target.name


def create_media(source, assets):
    assets.mkdir()
    priorities = {}
    for slug, path, desktop_width, phone_width, phone_aspect in (
        ("home", HERO_POSTER, 1440, 540, 0.5),
        ("early-bird", EARLY_BIRD, 1600, 900, 0.8),
    ):
        priorities[slug] = {
            "source": "/" + path,
            "desktop": save_photo(source / path, assets / f"{slug}-desktop.webp", desktop_width, 76),
            "phone": save_photo(source / path, assets / f"{slug}-phone.webp", phone_width, 75, phone_aspect),
        }

    photos = {}
    for slug, path in PHOTOS.items():
        photos["/" + str(Path(path).with_suffix(""))] = {
            "desktop": save_photo(source / path, assets / f"{slug}-1200.webp", 1200, 76),
            "phone": save_photo(source / path, assets / f"{slug}-640.webp", 640, 75),
        }

    hero = source / "assets/video/azura-hero-sunset-optimized.mp4"
    founder = source / "assets/video/azura-founder-story.mp4"
    videos = {
        "desktop": encode_video(hero, assets / "hero-desktop.mp4", "scale=960:-2,fps=24", 26, 650),
        "phone": encode_video(hero, assets / "hero-phone.mp4", "crop=trunc(ih*9/32)*2:ih,scale=360:640,fps=24", 26, 280),
        "founder": encode_video(founder, assets / "founder.mp4", "scale=360:-2,fps=24", 28, 300, audio=True),
    }
    (assets / "manifest.json").write_text(
        json.dumps({"priorities": priorities, "photos": photos, "videos": videos}, indent=2) + "\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE.parent / "public")
    parser.add_argument("--out", type=Path, default=HERE / "dist" / "azura-performance.zip")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="azura-performance-") as tmp:
        assets = Path(tmp) / "assets"
        create_media(args.source, assets)
        with ZipFile(args.out, "w", ZIP_DEFLATED) as archive:
            for file in sorted(PLUGIN.glob("*")):
                if file.is_file():
                    archive.write(file, f"azura-performance/{file.name}")
            for file in sorted(assets.iterdir()):
                archive.write(file, f"azura-performance/assets/{file.name}")
    print(f"{args.out} ({args.out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
