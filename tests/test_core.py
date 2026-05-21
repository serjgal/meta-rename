import logging
import pathlib
import sys
from unittest.mock import MagicMock, patch

import pytest

from src.core import parse_format_variables, process_files


@pytest.fixture
def temp_dir(tmp_path: pathlib.Path) -> pathlib.Path:
    """Create a temporary directory structure for testing."""
    # Create some directories and files
    (tmp_path / "subdir").mkdir()

    # File 1 in root
    f1 = tmp_path / "photo1.jpg"
    f1.write_text("photo1 content")

    # File 2 in subdir
    f2 = tmp_path / "subdir" / "photo2.JPG"
    f2.write_text("photo2 content")

    # Text file (should be ignored if target file type is jpg)
    f3 = tmp_path / "notes.txt"
    f3.write_text("notes")

    return tmp_path


def test_parse_format_variables() -> None:
    vars_found = parse_format_variables("{YYYY}-{MM}-{DD}_{ORIG}_ISO{ISO}")
    assert vars_found == {"YYYY", "MM", "DD", "ORIG", "ISO"}


def test_non_recursive_traversal(
    temp_dir: pathlib.Path, caplog: pytest.LogCaptureFixture
) -> None:
    # Set logging level to capture warnings
    caplog.set_level(logging.WARNING, logger="meta-rename")

    # Mock extract_metadata to return dummy values for datetime
    mock_meta = {"YYYY": "2026", "MM": "05", "DD": "21"}
    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir,
            file_types_str="jpg",
            format_string="{YYYY}-{MM}-{DD}_{ORIG}",
            copy_mode=False,
            dry_run=True,
            recursive=False,
        )

    # Non-recursive should process 1 file (photo1.jpg).
    # photo2.JPG is in subdir and should be skipped.
    assert processed == 1
    assert skipped == 0

    # Check warning about skipped subdirectories
    assert any(
        "Found subdirectories but recursive traversal is disabled" in record.message
        for record in caplog.records
    )


def test_recursive_traversal(temp_dir: pathlib.Path) -> None:
    mock_meta = {"YYYY": "2026", "MM": "05", "DD": "21"}
    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir,
            file_types_str="jpg",
            format_string="{YYYY}-{MM}-{DD}_{ORIG}",
            copy_mode=False,
            dry_run=True,
            recursive=True,
        )

    # Should process 2 files (photo1.jpg, photo2.JPG)
    assert processed == 2
    assert skipped == 0


def test_missing_metadata_skips(
    temp_dir: pathlib.Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, logger="meta-rename")

    # Mock extract_metadata to return dict without 'ISO' which is requested
    mock_meta = {"YYYY": "2026"}
    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir,
            file_types_str="jpg",
            format_string="{YYYY}_ISO{ISO}",
            copy_mode=False,
            dry_run=False,
            recursive=False,
        )

    assert processed == 0
    assert skipped == 1
    assert any(
        "missing requested metadata variables: ISO" in record.message
        for record in caplog.records
    )


def test_dry_run_does_not_modify_disk(temp_dir: pathlib.Path) -> None:
    mock_meta = {"YYYY": "2026", "MM": "05", "DD": "21"}

    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir,
            file_types_str="jpg",
            format_string="{YYYY}_{ORIG}",
            copy_mode=False,
            dry_run=True,
            recursive=False,
        )

    assert processed == 1
    # File should NOT be renamed on disk
    assert (temp_dir / "photo1.jpg").exists()
    assert not (temp_dir / "2026_photo1.jpg").exists()


def test_copy_mode(temp_dir: pathlib.Path) -> None:
    mock_meta = {"YYYY": "2026", "MM": "05", "DD": "21"}

    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir,
            file_types_str="jpg",
            format_string="{YYYY}_{ORIG}",
            copy_mode=True,
            dry_run=False,
            recursive=False,
        )

    assert processed == 1
    # Both original and new file should exist
    assert (temp_dir / "photo1.jpg").exists()
    assert (temp_dir / "2026_photo1.jpg").exists()


def test_rename_mode(temp_dir: pathlib.Path) -> None:
    mock_meta = {"YYYY": "2026", "MM": "05", "DD": "21"}

    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir,
            file_types_str="jpg",
            format_string="{YYYY}_{ORIG}",
            copy_mode=False,
            dry_run=False,
            recursive=False,
        )

    assert processed == 1
    # Original should be gone, new file should exist
    assert not (temp_dir / "photo1.jpg").exists()
    assert (temp_dir / "2026_photo1.jpg").exists()


def test_collision_skips_without_seq_and_force(
    temp_dir: pathlib.Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, logger="meta-rename")

    # Pre-create the destination file to cause a collision
    (temp_dir / "2026_photo1.jpg").write_text("existing content")

    mock_meta = {"YYYY": "2026"}
    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir / "photo1.jpg",
            file_types_str="jpg",
            format_string="{YYYY}_{ORIG}",
            copy_mode=False,
            dry_run=False,
            recursive=False,
        )

    assert processed == 0
    assert skipped == 1
    assert any("naming collision with" in record.message for record in caplog.records)


def test_collision_resolves_with_seq(temp_dir: pathlib.Path) -> None:
    # Pre-create the default destination file
    (temp_dir / "2026_photo1_01.jpg").write_text("existing content 01")

    mock_meta = {"YYYY": "2026"}
    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir / "photo1.jpg",
            file_types_str="jpg",
            format_string="{YYYY}_{ORIG}_{SEQ}",
            copy_mode=False,
            dry_run=False,
            recursive=False,
        )

    assert processed == 1
    assert skipped == 0
    # Should resolve collision by using _02 suffix
    assert (temp_dir / "2026_photo1_02.jpg").exists()
    assert not (temp_dir / "photo1.jpg").exists()


def test_collision_overwrites_with_force(temp_dir: pathlib.Path) -> None:
    # Pre-create the destination file
    dest = temp_dir / "2026_photo1.jpg"
    dest.write_text("existing content")

    mock_meta = {"YYYY": "2026"}
    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir / "photo1.jpg",
            file_types_str="jpg",
            format_string="{YYYY}_{ORIG}",
            copy_mode=False,
            dry_run=False,
            recursive=False,
            force=True,
        )

    assert processed == 1
    assert skipped == 0
    # Destination should have been overwritten with photo1's content
    assert dest.read_text() == "photo1 content"
    assert not (temp_dir / "photo1.jpg").exists()


@patch("sys.stdin.readline")
def test_interactive_mode_accept(
    mock_readline: MagicMock, temp_dir: pathlib.Path
) -> None:
    mock_readline.return_value = "y\n"
    mock_meta = {"YYYY": "2026"}

    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir,
            file_types_str="jpg",
            format_string="{YYYY}_{ORIG}",
            copy_mode=False,
            dry_run=False,
            recursive=False,
            interactive=True,
        )

    assert processed == 1
    assert skipped == 0
    assert (temp_dir / "2026_photo1.jpg").exists()


@patch("sys.stdin.readline")
def test_interactive_mode_decline(
    mock_readline: MagicMock, temp_dir: pathlib.Path
) -> None:
    mock_readline.return_value = "n\n"
    mock_meta = {"YYYY": "2026"}

    with patch("src.core.extract_metadata", return_value=mock_meta):
        processed, skipped = process_files(
            target_path=temp_dir,
            file_types_str="jpg",
            format_string="{YYYY}_{ORIG}",
            copy_mode=False,
            dry_run=False,
            recursive=False,
            interactive=True,
        )

    assert processed == 0
    assert skipped == 1
    assert not (temp_dir / "2026_photo1.jpg").exists()
    assert (temp_dir / "photo1.jpg").exists()
