import argparse
import logging
import pathlib
import sys
from typing import List, NoReturn

from .core import process_files


class MaxLevelFilter(logging.Filter):
    """Filter to ensure messages above or equal to a certain level are ignored."""

    def __init__(self, max_level: int) -> None:
        super().__init__()
        self.max_level = max_level

    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno < self.max_level


def setup_logging() -> None:
    """Set up separate stdout and stderr logging handlers for clean CLI output."""
    logger = logging.getLogger("meta-rename")
    logger.setLevel(logging.INFO)

    # Clean output handler for stdout (INFO and below)
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(logging.DEBUG)
    stdout_handler.addFilter(MaxLevelFilter(logging.WARNING))
    stdout_handler.setFormatter(logging.Formatter("%(message)s"))

    # Clean output handler for stderr (WARNING and above)
    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setLevel(logging.WARNING)
    stderr_handler.setFormatter(logging.Formatter("%(message)s"))

    logger.addHandler(stdout_handler)
    logger.addHandler(stderr_handler)


def parse_args(args: List[str]) -> argparse.Namespace:
    """Parse CLI arguments for meta-rename."""
    parser = argparse.ArgumentParser(
        description="Rename or copy files based on their extracted metadata safely."
    )

    # Positional Arguments
    parser.add_argument(
        "TARGET_PATH",
        type=str,
        help="Absolute or relative path to a file or directory.",
    )
    parser.add_argument(
        "FILE_TYPES",
        type=str,
        help="String of space- or comma-separated file extensions (e.g., 'HEIC txt'). Case-insensitive.",
    )
    parser.add_argument(
        "FORMAT_STRING",
        type=str,
        help="Template string for the new filename (e.g., '{YYYY}-{MM}-{DD}_{ORIG}').",
    )

    # Optional Flags
    parser.add_argument(
        "-c",
        "--copy",
        action="store_true",
        help="Create a renamed copy in the same location; keep original file untouched.",
    )
    parser.add_argument(
        "-d",
        "--dry-run",
        action="store_true",
        help="Print proposed changes to stdout without modifying disk.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Traverse subdirectories recursively. Warns if subdirectories are skipped when inactive.",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Prompt [y/N] before processing each file.",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Overwrite existing files if a naming collision occurs.",
    )

    return parser.parse_args(args)


def main() -> None:
    """CLI execution entrypoint."""
    setup_logging()
    logger = logging.getLogger("meta-rename")

    try:
        parsed_args = parse_args(sys.argv[1:])
        target_path = pathlib.Path(parsed_args.TARGET_PATH)

        processed, skipped = process_files(
            target_path=target_path,
            file_types_str=parsed_args.FILE_TYPES,
            format_string=parsed_args.FORMAT_STRING,
            copy_mode=parsed_args.copy,
            dry_run=parsed_args.dry_run,
            recursive=parsed_args.recursive,
            interactive=parsed_args.interactive,
            force=parsed_args.force,
        )

        logger.info(f"Done. Processed: {processed}, Skipped: {skipped}")

    except KeyboardInterrupt:
        logger.warning("\nOperation cancelled by user.")
        sys.exit(130)
    except Exception as e:
        logger.error(f"Execution failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
