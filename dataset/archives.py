"""Extract the supplied benchmark ZIPs without rewriting source data."""

from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import re
import sys
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZipFile

from dataset.catalog import DATASET_ROOT

ARCHIVE_ROOT = DATASET_ROOT.parent
ARCHIVES = (
    ("mapf-map.zip", "", ".map", "maps"),
    ("mapf-scen-random.zip", "scen-random", ".scen", "scenarios_random"),
    ("mapf-scen-even.zip", "scen-even", ".scen", "scenarios_even"),
)


@dataclass(frozen=True, slots=True)
class ExtractionReport:
    archive: str
    files: int
    bytes: int
    written: int


def extract_archives(
    source: Path = ARCHIVE_ROOT, root: Path = DATASET_ROOT
) -> tuple[ExtractionReport, ...]:
    """Extract original member bytes and verify previously extracted copies."""
    reports = []
    for archive_name, member_folder, extension, output_folder in ARCHIVES:
        output = root / output_folder
        output.mkdir(parents=True, exist_ok=True)
        if not output.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Dataset directory points outside the extraction root: {output}")
        with ZipFile(source / archive_name) as archive:
            members = []
            names = set()
            for member in archive.infolist():
                if member.is_dir() and member.filename == f"{member_folder}/":
                    continue
                entry = PurePosixPath(member.filename)
                expected_name = f"{member_folder}/{entry.name}" if member_folder else entry.name
                if (
                    member.filename != expected_name
                    or entry.suffix != extension
                    or not re.fullmatch(r"[A-Za-z0-9_-]+", entry.stem)
                ):
                    raise ValueError(f"Unexpected member in {archive_name}: {member.filename!r}")
                if entry.name.casefold() in names:
                    raise ValueError(f"Duplicate member in {archive_name}: {member.filename!r}")
                names.add(entry.name.casefold())
                members.append((member, output / entry.name))

            written = 0
            for member, target in members:
                data = archive.read(member)
                if target.is_symlink():
                    raise FileExistsError(f"Extraction target is a symbolic link: {target}")
                if target.exists():
                    if not target.is_file() or target.read_bytes() != data:
                        raise FileExistsError(f"Existing data differs from {archive_name}: {target}")
                    continue
                # A temporary file keeps interrupted writes from leaving a corrupt final file.
                temporary = NamedTemporaryFile(dir=output, delete=False)
                temp_path = Path(temporary.name)
                try:
                    with temporary:
                        temporary.write(data)
                    temp_path.rename(target)
                finally:
                    temp_path.unlink(missing_ok=True)
                written += 1

            reports.append(ExtractionReport(
                archive_name, len(members), sum(member.file_size for member, _ in members), written
            ))
    return tuple(reports)


def main() -> int:
    try:
        reports = extract_archives()
    except (OSError, BadZipFile, ValueError) as error:
        print(f"Dataset extraction failed: {error}", file=sys.stderr)
        return 1
    for report in reports:
        print(f"{report.archive}: {report.files:,} files, {report.bytes:,} bytes "
              f"({report.written:,} extracted, {report.files - report.written:,} verified)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
