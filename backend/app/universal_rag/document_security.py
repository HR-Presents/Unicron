import zipfile
from pathlib import Path

MAX_FILE_BYTES = 50 * 1024 * 1024
MAX_EXPANDED_BYTES = 200 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 10000
MAX_ENTRY_BYTES = 64 * 1024 * 1024
MAX_EXTRACTED_CHARACTERS = 5_000_000
MAX_DOCUMENT_CHUNKS = 10000


def validate_document(path):
    path = Path(path)

    size = path.stat().st_size

    if size == 0:
        raise ValueError("Empty document")

    if size > MAX_FILE_BYTES:
        raise ValueError("Document exceeds size limit")

    if path.suffix.lower() not in (".docx", ".xlsx"):
        return

    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()

            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise ValueError("Too many archive entries")

            total = 0

            for entry in entries:
                total += entry.file_size

                if entry.flag_bits & 1:
                    raise ValueError(
                        "Encrypted archive entry unsupported"
                    )

                if entry.file_size > MAX_ENTRY_BYTES:
                    raise ValueError(
                        "Archive entry exceeds resource limit"
                    )

                if total > MAX_EXPANDED_BYTES:
                    raise ValueError(
                        "Expanded document exceeds resource limit"
                    )

                name = entry.filename.replace("\\", "/")

                if (
                    name.startswith("/")
                    or ".." in name.split("/")
                    or ":" in name
                ):
                    raise ValueError(
                        "Unsafe archive entry path"
                    )

    except zipfile.BadZipFile as exc:
        raise ValueError(
            "Invalid Office document"
        ) from exc
