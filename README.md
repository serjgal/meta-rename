# meta-rename

A robust, safe, and modern command-line interface (CLI) tool written in Python 3 that renames or copies files based on their embedded metadata (such as EXIF camera data and creation timestamps) using a custom template format string.

---

## Safety-First Philosophy

`meta-rename` is built from the ground up prioritizing data safety. It treats files as critical assets:
- **Strict Metadata Verification**: If you request a metadata variable in the format string (e.g., `{ISO}`) and a file lacks that metadata (e.g., a `.txt` file, or a photo without EXIF headers), the file is safely skipped and left completely untouched. The tool never guesses or falls back to system-level timestamps when metadata is missing.
- **Collision Protection**: If the target filename already exists, the script will skip the file and log a warning unless:
  - `{SEQ}` is present in the format string (automatically resolving conflicts by incrementing a suffix counter `01`, `02`, etc.).
  - `--force` (`-f`) is actively set to explicitly allow overwriting.

---

## Key Features

- **Safe-by-default execution**: Skip metadata-missing files and prevent accidental overwrites.
- **Copy Mode (`-c`)**: Make renamed copies of your files while leaving the originals completely untouched.
- **Dry-run Mode (`-d`)**: Safely preview all file operations on standard output before performing any write action on disk.
- **Interactive Mode (`-i`)**: Prompt for confirmation before renaming/copying each individual file.
- **Recursive Traversal (`-r`)**: Process directories recursively. If not enabled, directories inside the target path are safely skipped with a log warning.
- **Extensible Architecture**: Fully decoupled metadata parser module (`metadata.py`) that separates the data parsing from the file renaming loop.

---

## Installation

Ensure you have Python 3 (Python 3.10+ recommended) installed.

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/meta-rename.git
   cd meta-rename
   ```

2. **Install dependencies**:
   Using the automation Makefile:
   ```bash
   make install
   ```
   Or manually:
   ```bash
   pip install -r requirements.txt
   ```

---

## CLI Usage

```bash
python3 -m src.main [OPTIONS] <TARGET_PATH> <FILE_TYPES> <FORMAT_STRING>
```

### Positional Arguments

| Argument | Description |
| :--- | :--- |
| `TARGET_PATH` | Absolute or relative path to a target file or a directory containing target files. |
| `FILE_TYPES` | Case-insensitive space- or comma-separated list of file extensions (e.g., `"jpg,png"`, `"HEIC txt"`). |
| `FORMAT_STRING` | Template string specifying the new filename format, utilizing curly-braced variables (e.g., `"{YYYY}-{MM}-{DD}_{ORIG}"`). |

### Optional Flags

| Flag | Long Option | Description |
| :--- | :--- | :--- |
| `-c` | `--copy` | Create a renamed copy in the target directory instead of renaming/moving the original file. |
| `-d` | `--dry-run` | Perform a trial run. Logs proposed operations without making any filesystem modifications. |
| `-r` | `--recursive` | Traverse subdirectories recursively. When inactive, directories are skipped with a warning. |
| `-i` | `--interactive`| Prompt for verification before performing each rename/copy operation. |
| `-f` | `--force` | Force overwrite existing destination files if a name collision occurs. |

---

## Template Variables

`meta-rename` supports the following template variables within the `FORMAT_STRING`:

### Time-Based (EXIF or Filesystem)
* `{YYYY}`: 4-digit year of creation/modification (e.g., `2026`).
* `{MM}`: 2-digit month of creation/modification (e.g., `05`).
* `{DD}`: 2-digit day of creation/modification (e.g., `21`).
* `{hh}`: 2-digit hour of creation/modification (e.g., `14`).
* `{mm}`: 2-digit minute of creation/modification (e.g., `04`).
* `{ss}`: 2-digit second of creation/modification (e.g., `37`).

### Camera-Based (EXIF header only)
* `{ISO}`: Camera ISO rating (e.g., `100`).
* `{APERTURE}`: Lens aperture (F-number) as a decimal (e.g., `2.8`).
* `{SHUTTER}`: Camera exposure/shutter speed (e.g., `1/250` converted safely to filename-friendly `1-250`).
* `{MODEL}`: Camera model name (e.g., `iPhone 12 Pro` sanitized of illegal filename characters).

### Utilities
* `{ORIG}`: The original filename (excluding its extension).
* `{SEQ}`: A two-digit sequential counter starting at `01` to automatically resolve name collisions. It increments (e.g., `02`, `03`...) until a unique name is found.

---

## Practical Examples

1. **Rename all HEIC images to their EXIF date/time template**:
   ```bash
   python3 -m src.main ./photos "HEIC" "{YYYY}-{MM}-{DD}_{hh}-{mm}-{ss}"
   ```

2. **Dry-run a copy of JPGs, appending the camera model, exposure, and a sequence counter**:
   ```bash
   python3 -m src.main -d -c ./photos "jpg" "{YYYY}_{MODEL}_{SHUTTER}_{SEQ}"
   ```

3. **Interactively rename txt files, prefixing them with their modified date**:
   ```bash
   python3 -m src.main -i ./docs "txt" "{YYYY}-{MM}-{DD}_{ORIG}"
   ```

---

## Development, Linting, and Testing

The codebase includes an automation `Makefile` for developer tasks:

- **Run unit tests**:
  ```bash
  make test
  ```
- **Run static type checking (`mypy`) & styling validation (`black`)**:
  ```bash
  make lint
  ```
- **Generate the compiled man page**:
  ```bash
  make man
  ```

---

## Documentation (Man Page)

The manual page source is written in Pandoc-ready Markdown at `docs/meta-rename.1.md`. 
To build and view the compiled man page on Unix systems:

1. Compile the man page (requires `pandoc` installed):
   ```bash
   make man
   ```
2. Read the compiled man page:
   ```bash
   man ./docs/meta-rename.1
   ```
