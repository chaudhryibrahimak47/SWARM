"""Check the extraction workflow, scenario lookup, and warehouse dataset audit."""

from pathlib import Path
from zipfile import ZipFile

import pytest

from dataset.archives import ARCHIVES, extract_archives
from dataset.audit import audit_warehouses
from dataset.catalog import WAREHOUSE_NAMES, map_path, scenario_numbers, scenario_path


@pytest.fixture
def archives(tmp_path: Path) -> Path:
    source = tmp_path / "archives"
    source.mkdir()
    for archive_name, directory, extension, _ in ARCHIVES:
        with ZipFile(source / archive_name, "w") as archive:
            name = f"test{extension}"
            member = f"{directory}/{name}" if directory else name
            archive.writestr(member, b"benchmark data\r\n")
    return source


def test_extraction_preserves_member_bytes_and_verifies_on_repeat(
    archives: Path, tmp_path: Path
) -> None:
    output = tmp_path / "dataset"
    original_zip_bytes = {file.name: file.read_bytes() for file in archives.iterdir()}

    first = extract_archives(archives, output)
    repeated = extract_archives(archives, output)

    assert [report.written for report in first] == [1, 1, 1]
    assert [report.written for report in repeated] == [0, 0, 0]
    for archive_name, _, extension, folder in ARCHIVES:
        assert (output / folder / f"test{extension}").read_bytes() == b"benchmark data\r\n"
        assert (archives / archive_name).read_bytes() == original_zip_bytes[archive_name]


def test_extraction_refuses_to_overwrite_changed_data(archives: Path, tmp_path: Path) -> None:
    output = tmp_path / "dataset"
    extract_archives(archives, output)
    changed = output / "maps" / "test.map"
    changed.write_bytes(b"local changes")

    with pytest.raises(FileExistsError, match="Existing data differs"):
        extract_archives(archives, output)

    assert changed.read_bytes() == b"local changes"


def test_extraction_rejects_members_outside_the_expected_folder(
    archives: Path, tmp_path: Path
) -> None:
    with ZipFile(archives / "mapf-map.zip", "a") as archive:
        archive.writestr("../test.map", b"unexpected member")
    output = tmp_path / "dataset"

    with pytest.raises(ValueError, match="Unexpected member"):
        extract_archives(archives, output)

    assert list((output / "maps").iterdir()) == []


def test_scenario_numbers_are_canonical_and_sorted_numerically(tmp_path: Path) -> None:
    name = WAREHOUSE_NAMES[0]
    directory = scenario_path(name, "even", 1, root=tmp_path).parent
    directory.mkdir()
    for suffix in ["1", "12", "2", "03", "extra-4", "0"]:
        (directory / f"{name}-even-{suffix}.scen").touch()
    (directory / f"{name}-even-3.scen").mkdir()

    assert scenario_numbers(name, "even", root=tmp_path) == (1, 2, 12)
    assert scenario_numbers(name, "random", root=tmp_path) == ()


def test_audit_rejects_disconnected_start_and_goal(tmp_path: Path) -> None:
    name = WAREHOUSE_NAMES[0]
    layout = map_path(name, root=tmp_path)
    layout.parent.mkdir()
    layout.write_text("type octile\nheight 1\nwidth 3\nmap\n.T.\n", encoding="ascii")
    scenario_path(name, "random", 1, root=tmp_path).parent.mkdir()
    for number in range(1, 26):
        scenario_path(name, "random", number, root=tmp_path).write_text(
            f"version 1\n0 {name}.map 3 1 0 0 2 0 2\n", encoding="ascii"
        )

    with pytest.raises(ValueError, match="unreachable goal for robot 1"):
        audit_warehouses(tmp_path)


def test_audit_all_extracted_warehouse_scenarios() -> None:
    reports = audit_warehouses()
    rows = {(report.warehouse, report.family): report.rows for report in reports}

    assert len(reports) == 8
    assert all(report.files == 25 for report in reports)
    assert [rows[name, "random"] for name in WAREHOUSE_NAMES] == [25_000] * 4
    assert [rows[name, "even"] for name in WAREHOUSE_NAMES] == [11_170, 12_230, 22_740, 24_990]
