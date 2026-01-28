import sys
from pathlib import Path

import pytest


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import bundle_bib  # noqa: E402


def test_normalize_text():
    assert bundle_bib.normalize_text("  A{B}--C!  ") == "a b c"


def test_extract_doi():
    entry = {"doi": "https://doi.org/10.1234/ABC"}
    assert bundle_bib.extract_doi(entry) == "10.1234/abc"


def test_extract_arxiv_id():
    entry = {"eprint": "arXiv:2401.01234"}
    assert bundle_bib.extract_arxiv_id(entry) == "2401.01234"


def test_compute_fingerprint_priority():
    entry = {"doi": "10.1000/xyz", "eprint": "2401.01234"}
    assert bundle_bib.compute_fingerprint(entry) == "doi:10.1000/xyz"

    entry = {"eprint": "2401.01234"}
    assert bundle_bib.compute_fingerprint(entry) == "arxiv:2401.01234"

    entry = {"title": "A Study", "year": "2020", "author": "Lee, Min"}
    assert bundle_bib.compute_fingerprint(entry).startswith("fallback:")


def test_deduplicate_entries_richer_metadata_wins():
    entry_a = {
        "ENTRYTYPE": "article",
        "ID": "smith2023a",
        "title": "A",
        "year": "2023",
        "doi": "10.1/abc",
    }
    entry_b = {
        "ENTRYTYPE": "article",
        "ID": "smith2023b",
        "title": "A",
        "year": "2023",
        "doi": "10.1/abc",
        "journal": "Journal",
    }

    entries, stats = bundle_bib.deduplicate_entries([entry_a, entry_b], [0, 1])
    assert len(entries) == 1
    assert entries[0]["ID"] == "smith2023b"
    assert stats["deduped"] == 1
    assert stats["conflicts"] == 1


def test_deduplicate_entries_earlier_topic_wins_on_tie():
    entry_a = {
        "ENTRYTYPE": "article",
        "ID": "late",
        "title": "A",
        "year": "2023",
        "doi": "10.1/abc",
    }
    entry_b = {
        "ENTRYTYPE": "article",
        "ID": "early",
        "title": "A",
        "year": "2023",
        "doi": "10.1/abc",
    }

    entries, stats = bundle_bib.deduplicate_entries([entry_a, entry_b], [1, 0])
    assert len(entries) == 1
    assert entries[0]["ID"] == "early"
    assert stats["conflicts"] == 1


def test_sort_entries_stable_key():
    entries = [
        {"ID": "bKey", "year": "2022", "title": "Z"},
        {"ID": "aKey", "year": "2023", "title": "A"},
        {"ID": "aKey", "year": "2022", "title": "B"},
    ]
    sorted_entries = bundle_bib.sort_entries(entries)
    assert [e["year"] for e in sorted_entries] == ["2022", "2023", "2022"]
    assert [e["title"] for e in sorted_entries] == ["B", "A", "Z"]


def test_write_bundle_outputs_file(tmp_path: Path):
    out_path = tmp_path / "bundle.bib"
    entries = [
        {
            "ENTRYTYPE": "article",
            "ID": "test2020",
            "title": "A Title",
            "year": "2020",
        }
    ]
    bundle_bib.write_bundle(str(out_path), entries)
    assert out_path.exists()
    content = out_path.read_text(encoding="utf-8")
    assert "@article{test2020" in content
