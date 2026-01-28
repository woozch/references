import sys
from pathlib import Path

import pytest


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import bib2format  # noqa: E402


def test_warn_extension_mismatch():
    with pytest.warns(UserWarning):
        bib2format.warn_extension_mismatch("output.txt", "md")


def test_build_pandoc_input(tmp_path: Path):
    out_path = tmp_path / "in.md"
    bib2format.build_pandoc_input(
        str(out_path),
        title="References",
        lang="en",
        bib_path="/path/to/bundle.bib",
    )
    content = out_path.read_text(encoding="utf-8")
    assert "title: References" in content
    assert "lang: en" in content
    assert "bibliography: /path/to/bundle.bib" in content
    assert "nocite: |" in content
    assert "  @*" in content


def test_ensure_pandoc_missing(monkeypatch):
    monkeypatch.setattr(bib2format, "which", lambda _: None)
    with pytest.raises(SystemExit):
        bib2format.ensure_pandoc()


def test_run_pandoc_calls_subprocess(monkeypatch, tmp_path: Path):
    called = {}

    def fake_run(cmd, check):
        called["cmd"] = cmd
        called["check"] = check

    monkeypatch.setattr(bib2format.subprocess, "run", fake_run)

    in_md = tmp_path / "in.md"
    in_md.write_text("test", encoding="utf-8")
    bib2format.run_pandoc(
        str(in_md),
        csl_path="/path/to/style.csl",
        out_path="/path/to/out.md",
        to_format="md",
    )

    assert called["check"] is True
    assert "--citeproc" in called["cmd"]
    assert "--csl" in called["cmd"]
    assert "-t" in called["cmd"]
    assert "gfm" in called["cmd"]


def test_run_pandoc_docx_no_markdown_target(monkeypatch, tmp_path: Path):
    called = {}

    def fake_run(cmd, check):
        called["cmd"] = cmd
        called["check"] = check

    monkeypatch.setattr(bib2format.subprocess, "run", fake_run)

    in_md = tmp_path / "in.md"
    in_md.write_text("test", encoding="utf-8")
    bib2format.run_pandoc(
        str(in_md),
        csl_path="/path/to/style.csl",
        out_path="/path/to/out.docx",
        to_format="docx",
    )

    assert "-t" not in called["cmd"]
    assert "gfm" not in called["cmd"]


def test_validate_paths_missing(tmp_path: Path):
    bib_path = tmp_path / "missing.bib"
    csl_path = tmp_path / "missing.csl"
    with pytest.raises(SystemExit):
        bib2format.validate_paths(str(bib_path), str(csl_path))
