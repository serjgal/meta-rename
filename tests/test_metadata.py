import datetime
import pathlib
from unittest.mock import MagicMock, mock_open, patch

from src.metadata import (
    extract_metadata,
    parse_exif_date,
    sanitize_value,
)


def test_sanitize_value() -> None:
    assert sanitize_value("iPhone / 12") == "iPhone - 12"
    assert sanitize_value("Canon:EOS") == "Canon-EOS"
    assert sanitize_value('Model "Pro"') == "Model -Pro-"
    assert sanitize_value("  Clean Model  ") == "Clean Model"


def test_parse_exif_date() -> None:
    # Standard format
    dt = parse_exif_date("2026:05:21 13:42:01")
    assert dt is not None
    assert dt.year == 2026
    assert dt.month == 5
    assert dt.day == 21
    assert dt.hour == 13
    assert dt.minute == 42
    assert dt.second == 1

    # Alternative format with hyphens
    dt = parse_exif_date("2026-05-21 13:42:01")
    assert dt is not None
    assert dt.year == 2026

    # Regex fallback format
    dt = parse_exif_date("2026/05/21 13:42:01")
    assert dt is not None
    assert dt.year == 2026

    # Invalid format
    assert parse_exif_date("not-a-date") is None


@patch("src.metadata.exifread.process_file")
def test_extract_metadata_exif(mock_process: MagicMock) -> None:
    # Set up mocked exifread tags
    mock_tags = {
        "Image Model": "Canon EOS 5D",
        "EXIF ISOSpeedRatings": "[200]",
        "EXIF FNumber": "35/10",
        "EXIF ExposureTime": "1/125",
        "EXIF DateTimeOriginal": "2024:06:15 10:20:30",
    }
    mock_process.return_value = mock_tags

    # We open a dummy mock file
    with patch("builtins.open", mock_open()):
        extracted = extract_metadata(
            pathlib.Path("dummy.jpg"),
            {"MODEL", "ISO", "APERTURE", "SHUTTER", "YYYY", "MM", "DD"},
        )

    assert extracted["MODEL"] == "Canon EOS 5D"
    assert extracted["ISO"] == "200"
    assert extracted["APERTURE"] == "3.5"
    assert extracted["SHUTTER"] == "1-125"
    assert extracted["YYYY"] == "2024"
    assert extracted["MM"] == "06"
    assert extracted["DD"] == "15"


@patch("src.metadata.exifread.process_file")
def test_extract_metadata_no_exif(mock_process: MagicMock) -> None:
    # No EXIF data returned
    mock_process.return_value = {}

    test_path = pathlib.Path("dummy.jpg")
    with patch("builtins.open", mock_open()):
        extracted = extract_metadata(
            test_path, {"YYYY", "MM", "DD", "hh", "mm", "ss", "ISO"}
        )

    # Timestamps and ISO should NOT be resolved, dict should be empty
    assert extracted == {}
