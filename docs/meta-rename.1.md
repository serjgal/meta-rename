% META-RENAME(1) | User Commands
%
% May 2026

# NAME

meta-rename - rename or copy files safely based on extracted metadata

# SYNOPSIS

**python3 -m src.main** [*OPTIONS*] *TARGET_PATH* *FILE_TYPES* *FORMAT_STRING*

# DESCRIPTION

**meta-rename** is a robust CLI tool designed for developers, photographers, and data hoarders who need to organize files dynamically based on embedded metadata. The core philosophy of this tool is **Safety First**: it assumes the user's data is critical and defaults to non-destructive actions.

If a file is missing the requested metadata, or if a collision would occur without resolution options, **meta-rename** will skip the file and log a warning to ensure no data is lost or silently overwritten.

# POSITIONALS

**TARGET_PATH**
:   Absolute or relative path to a target file or directory containing files to rename.

**FILE_TYPES**
:   A space- or comma-separated list of file extensions to process (e.g., "HEIC txt", "jpg,png"). Matching is case-insensitive.

**FORMAT_STRING**
:   Template string specifying the new filename format. Variables are enclosed in curly braces (e.g., "{YYYY}-{MM}-{DD}_{ORIG}").

# OPTIONS

**-c, --copy**
:   Create a renamed copy in the same location instead of renaming/moving the original file. The original file remains untouched.

**-d, --dry-run**
:   Perform a trial run of the renaming process. Prints proposed operations to standard output without making any filesystem modifications.

**-r, --recursive**
:   Traverse subdirectories recursively. When inactive, **meta-rename** skips found subdirectories and logs a warning.

**-i, --interactive**
:   Prompt for confirmation `[y/N]` before renaming or copying each individual file.

**-f, --force**
:   Overwrite existing destination files if a name collision occurs.

# FORMAT VARIABLES

The format string supports the following template variables:

## Time (EXIF or Filesystem)

**{YYYY}**
:   4-digit year of creation/modification (e.g., 2026).

**{MM}**
:   2-digit month of creation/modification (01-12).

**{DD}**
:   2-digit day of creation/modification (01-31).

**{hh}**
:   2-digit hour of creation/modification (00-23).

**{mm}**
:   2-digit minute of creation/modification (00-59).

**{ss}**
:   2-digit second of creation/modification (00-59).

## Camera (EXIF only)

**{ISO}**
:   Camera ISO rating (e.g., 100).

**{APERTURE}**
:   Lens aperture (F-number) as a decimal (e.g., 1.8).

**{SHUTTER}**
:   Camera exposure time (e.g., 1/250).

**{MODEL}**
:   Camera model name (e.g., iPhone 12 Pro). Characters that are invalid in filenames are automatically sanitized.

## Utilities

**{ORIG}**
:   The original filename excluding its extension.

**{SEQ}**
:   A sequential counter starting at `01` to resolve filename collisions. If a collision is encountered, the sequence increments (e.g., `02`, `03`...) until a unique filename is found.

# SAFETY RULES

1.  **Missing Metadata:** If the format string contains variables that cannot be resolved for a file (e.g. asking for `{ISO}` on a `.txt` file or an image without EXIF headers), the file **MUST NOT** be altered. The script skips the file and logs a warning.
2.  **Collision Handling:** If the target filename already exists, the script will skip and log a warning unless:
    *   **{SEQ}** is present in the format string (collision resolved by incrementing the sequence counter).
    *   **-f, --force** is active (existing destination is overwritten).
3.  **Pathlib-Based Execution:** All file operations use robust path manipulation to ensure cross-platform safety.

# EXAMPLES

Rename all HEIC images in the current directory to their original name plus camera model:
:   `python3 -m src.main . "HEIC" "{ORIG}_{MODEL}"`

Dry-run copy of JPGs to a date format with sequential counter for collisions:
:   `python3 -m src.main -d -c ./photos "jpg" "{YYYY}-{MM}-{DD}_{SEQ}"`
