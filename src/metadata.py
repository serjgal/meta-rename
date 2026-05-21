import datetime
import logging
import pathlib
import re
from typing import Dict, Optional, Set

import exifread  # type: ignore

logger = logging.getLogger("meta-rename")


def sanitize_value(val: str) -> str:
    """Sanitize metadata values so they are safe to use in filenames."""
    # Replace characters that are invalid in filenames (e.g., /, \, :, *, ?, ", <, >, |) with a hyphen
    invalid_chars = r'[\\/:*?"<>|]'
    sanitized = re.sub(invalid_chars, "-", val)
    return sanitized.strip()


def parse_exif_date(date_str: str) -> Optional[datetime.datetime]:
    """Parse EXIF date string into datetime object with various fallback patterns."""
    clean_str = date_str.strip()
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            return datetime.datetime.strptime(clean_str, fmt)
        except ValueError:
            continue

    # Try regex fallback for flexible matches
    match = re.search(
        r"(\d{4})[.:\-/](\d{2})[.:\-/](\d{2})\s+(\d{2})[.:\-/](\d{2})[.:\-/](\d{2})",
        clean_str,
    )
    if match:
        try:
            return datetime.datetime(
                year=int(match.group(1)),
                month=int(match.group(2)),
                day=int(match.group(3)),
                hour=int(match.group(4)),
                minute=int(match.group(5)),
                second=int(match.group(6)),
            )
        except ValueError:
            pass
    return None


def extract_metadata(path: pathlib.Path, requested_vars: Set[str]) -> Dict[str, str]:
    """
    Extract requested metadata variables from a file.

    Supported variables:
      Time: {YYYY}, {MM}, {DD}, {hh}, {mm}, {ss}
      Camera: {ISO}, {APERTURE}, {SHUTTER}, {MODEL}

    Returns a dictionary of found variable name -> formatted value.
    If a requested variable cannot be resolved, it will be absent from the dict.
    """
    metadata: Dict[str, str] = {}

    # Check if we even need to open the file for EXIF
    camera_vars = {"ISO", "APERTURE", "SHUTTER", "MODEL"}
    date_vars = {"YYYY", "MM", "DD", "hh", "mm", "ss"}

    needed_camera = requested_vars.intersection(camera_vars)
    needed_date = requested_vars.intersection(date_vars)

    if not needed_camera and not needed_date:
        return metadata

    # Try reading EXIF data for image files
    exif_data = {}
    has_exif = False
    try:
        # Exifread expects a binary file
        with open(path, "rb") as f:
            exif_data = exifread.process_file(f, details=False)
            if exif_data:
                has_exif = True
    except Exception as e:
        logger.debug(f"Failed to read EXIF from {path.name}: {e}")

    # 1. Process Date/Time variables
    if needed_date:
        dt: Optional[datetime.datetime] = None

        # Try to find date in EXIF tags first
        date_tags = [
            "EXIF DateTimeOriginal",
            "EXIF DateTimeDigitized",
            "Image DateTime",
        ]
        for tag in date_tags:
            if tag in exif_data:
                dt_str = str(exif_data[tag])
                dt = parse_exif_date(dt_str)
                if dt:
                    logger.debug(
                        f"Extracted date '{dt}' from EXIF tag '{tag}' for {path.name}"
                    )
                    break

        if dt:
            metadata["YYYY"] = f"{dt.year:04d}"
            metadata["MM"] = f"{dt.month:02d}"
            metadata["DD"] = f"{dt.day:02d}"
            metadata["hh"] = f"{dt.hour:02d}"
            metadata["mm"] = f"{dt.minute:02d}"
            metadata["ss"] = f"{dt.second:02d}"

    # 2. Process Camera variables
    if needed_camera and has_exif:
        # ISO
        if "ISO" in needed_camera and "EXIF ISOSpeedRatings" in exif_data:
            iso_val = str(exif_data["EXIF ISOSpeedRatings"]).strip("[]")
            if iso_val:
                metadata["ISO"] = sanitize_value(iso_val)

        # Aperture
        if "APERTURE" in needed_camera:
            aperture_val = None
            if "EXIF FNumber" in exif_data:
                aperture_val = str(exif_data["EXIF FNumber"])
            elif "EXIF ApertureValue" in exif_data:
                aperture_val = str(exif_data["EXIF ApertureValue"])

            if aperture_val:
                # Handle ratio representations like '9/5' or '85/10'
                if "/" in aperture_val:
                    try:
                        num, denom = aperture_val.split("/")
                        aperture_val = f"{float(num) / float(denom):.1f}"
                    except (ValueError, ZeroDivisionError):
                        pass
                metadata["APERTURE"] = sanitize_value(aperture_val)

        # Shutter speed / Exposure time
        if "SHUTTER" in needed_camera:
            shutter_val = None
            if "EXIF ExposureTime" in exif_data:
                shutter_val = str(exif_data["EXIF ExposureTime"])
            elif "EXIF ShutterSpeedValue" in exif_data:
                shutter_val = str(exif_data["EXIF ShutterSpeedValue"])

            if shutter_val:
                metadata["SHUTTER"] = sanitize_value(shutter_val)

        # Camera Model
        if "MODEL" in needed_camera and "Image Model" in exif_data:
            model_val = str(exif_data["Image Model"])
            if model_val:
                metadata["MODEL"] = sanitize_value(model_val)

    return metadata
