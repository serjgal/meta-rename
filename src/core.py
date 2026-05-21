import logging
import pathlib
import re
import shutil
import sys
from typing import Dict, List, Set, Tuple

from .metadata import extract_metadata

logger = logging.getLogger("meta-rename")


def parse_format_variables(format_string: str) -> Set[str]:
    """Extract all variables enclosed in curly braces from the format string."""
    return set(re.findall(r"\{([A-Za-z0-9_]+)\}", format_string))


def process_files(
    target_path: pathlib.Path,
    file_types_str: str,
    format_string: str,
    copy_mode: bool = False,
    dry_run: bool = False,
    recursive: bool = False,
    interactive: bool = False,
    force: bool = False,
) -> Tuple[int, int]:
    """
    Process matching files at target_path according to specifications.

    Returns:
        A tuple of (processed_count, skipped_count).
    """
    # 1. Parse target extensions
    extensions = {
        ext.strip().lower()
        for ext in re.split(r"[,\s]+", file_types_str)
        if ext.strip()
    }

    if not extensions:
        logger.error("No valid file extensions specified.")
        return 0, 0

    # 2. Collect target files
    files_to_process: List[pathlib.Path] = []

    if target_path.is_file():
        # If it's a file, check if its extension matches
        ext = target_path.suffix.lstrip(".").lower()
        if ext in extensions:
            files_to_process.append(target_path)
    elif target_path.is_dir():
        if recursive:
            # Recursive traversal
            for path in target_path.rglob("*"):
                if path.is_file():
                    ext = path.suffix.lstrip(".").lower()
                    if ext in extensions:
                        files_to_process.append(path)
        else:
            # Non-recursive traversal
            has_subdirs = False
            for path in target_path.iterdir():
                if path.is_dir():
                    has_subdirs = True
                elif path.is_file():
                    ext = path.suffix.lstrip(".").lower()
                    if ext in extensions:
                        files_to_process.append(path)
            if has_subdirs:
                logger.warning(
                    "Warning: Found subdirectories but recursive traversal is disabled (-r/--recursive is inactive). Subdirectories skipped."
                )
    else:
        logger.error(f"Error: Target path '{target_path}' does not exist.")
        return 0, 0

    if not files_to_process:
        logger.info("No matching files found to process.")
        return 0, 0

    # 3. Parse variables from the format string
    requested_vars = parse_format_variables(format_string)

    processed_count = 0
    skipped_count = 0
    used_dest_paths: Set[pathlib.Path] = set()

    for path in files_to_process:
        # Extract metadata
        # Remove 'SEQ' and 'ORIG' from the query to metadata extractor since they are handled locally
        metadata_vars = requested_vars - {"SEQ", "ORIG"}

        try:
            metadata = extract_metadata(path, metadata_vars)
        except Exception as e:
            logger.warning(
                f"Warning: Failed to extract metadata for {path.name}: {e}. Skipping file."
            )
            skipped_count += 1
            continue

        if "ORIG" in requested_vars:
            metadata["ORIG"] = path.stem

        # Check for missing metadata variables
        missing_vars = metadata_vars - set(metadata.keys())
        if missing_vars:
            logger.warning(
                f"Warning: Skipping file '{path.name}': missing requested metadata variables: {', '.join(missing_vars)}"
            )
            skipped_count += 1
            continue

        # Formulate destination filename
        dest_dir = path.parent
        suffix = path.suffix

        dest_path: pathlib.Path
        action_verb = "Copying" if copy_mode else "Renaming"

        # Handle formatting and collision resolution
        if "SEQ" in requested_vars:
            seq_num = 1
            while True:
                # Format name with current sequence number
                new_name = format_string
                for var, val in metadata.items():
                    new_name = new_name.replace(f"{{{var}}}", val)
                new_name = new_name.replace("{SEQ}", f"{seq_num:02d}")
                candidate_path = dest_dir / f"{new_name}{suffix}"

                # Check collision (disk check and in-memory batch check)
                if (
                    not candidate_path.exists()
                    and candidate_path not in used_dest_paths
                ):
                    dest_path = candidate_path
                    break
                seq_num += 1
        else:
            # Format name without sequence
            new_name = format_string
            for var, val in metadata.items():
                new_name = new_name.replace(f"{{{var}}}", val)
            candidate_path = dest_dir / f"{new_name}{suffix}"

            # Check collision
            if candidate_path.exists() or candidate_path in used_dest_paths:
                if force:
                    dest_path = candidate_path
                else:
                    if candidate_path.exists():
                        reason = "{SEQ} is missing from the format string and --force is inactive."
                    else:
                        reason = f"'{candidate_path.name}' is already targeted in this run and --force is inactive."
                    logger.warning(
                        f"Warning: Skipping file '{path.name}': naming collision with '{candidate_path.name}' and {reason}"
                    )
                    skipped_count += 1
                    continue
            else:
                dest_path = candidate_path

        # If the destination is exactly the same as source, skip processing
        if dest_path.resolve() == path.resolve():
            logger.info(f"File '{path.name}' is already named correctly.")
            processed_count += 1
            # Add to used paths so other files don't collide with it
            used_dest_paths.add(dest_path)
            continue

        # Interactive check
        if interactive and not dry_run:
            prompt_msg = f"{action_verb} '{path.relative_to(target_path.parent) if target_path.parent != target_path else path.name}' -> '{dest_path.name}'? [y/N]: "
            sys.stdout.write(prompt_msg)
            sys.stdout.flush()
            response = sys.stdin.readline().strip().lower()
            if response not in ("y", "yes"):
                logger.info(f"Skipped '{path.name}' by user request.")
                skipped_count += 1
                continue

        # Execute
        try:
            if dry_run:
                logger.info(
                    f"[DRY-RUN] {action_verb} '{path.name}' -> '{dest_path.name}'"
                )
                processed_count += 1
                used_dest_paths.add(dest_path)
            else:
                if copy_mode:
                    shutil.copy2(path, dest_path)
                else:
                    path.rename(dest_path)
                logger.info(
                    f"Success: {action_verb} '{path.name}' -> '{dest_path.name}'"
                )
                processed_count += 1
                used_dest_paths.add(dest_path)
        except Exception as e:
            logger.error(f"Error: Failed to process file '{path.name}': {e}")
            skipped_count += 1

    return processed_count, skipped_count
