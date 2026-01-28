#!/usr/bin/env python3
import argparse
import os
import subprocess
import sys
import tempfile
import warnings
from shutil import which


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert bundle BibTeX to formatted references via Pandoc."
    )
    parser.add_argument("--bib", required=True, help="Path to bundle .bib file")
    parser.add_argument(
        "--csl",
        default="modern-language-association.csl",
        help="Path to CSL file (default: modern-language-association.csl)",
    )
    parser.add_argument("--to", required=True, choices=["md", "docx"], help="Output format")
    parser.add_argument("--out", required=True, help="Output file path")
    parser.add_argument("--title", default="References", help="Bibliography title")
    parser.add_argument("--lang", default="en", help="Pandoc language tag")
    parser.add_argument("--quiet", action="store_true", help="Suppress summary output")
    return parser.parse_args()


def ensure_pandoc() -> None:
    if which("pandoc") is None:
        raise SystemExit(
            "Pandoc not found in PATH. Install it from https://pandoc.org/installing.html"
        )


def validate_paths(bib_path: str, csl_path: str) -> None:
    if not os.path.isfile(bib_path):
        raise SystemExit(f"BibTeX file not found: {bib_path}")
    if not os.path.isfile(csl_path):
        raise SystemExit(f"CSL file not found: {csl_path}")


def warn_extension_mismatch(out_path: str, to_format: str) -> None:
    ext = os.path.splitext(out_path)[1].lower()
    expected = ".md" if to_format == "md" else ".docx"
    if ext and ext != expected:
        warnings.warn(
            f"Output extension {ext} does not match --to {to_format}; "
            "writing anyway.",
            stacklevel=2,
        )


def build_pandoc_input(
    tmp_path: str,
    title: str,
    lang: str,
    bib_path: str,
) -> None:
    content = (
        "---\n"
        f"title: {title}\n"
        f"lang: {lang}\n"
        f"bibliography: {bib_path}\n"
        "nocite: |\n"
        "  @*\n"
        "---\n"
    )
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(content)


def run_pandoc(
    in_md: str,
    csl_path: str,
    out_path: str,
    to_format: str,
) -> None:
    cmd = ["pandoc", in_md, "--citeproc", "--csl", csl_path, "-o", out_path]
    if to_format == "md":
        cmd.extend(["-t", "gfm"])
    subprocess.run(cmd, check=True)


def main() -> None:
    args = parse_args()
    bib_path = os.path.abspath(args.bib)
    csl_path = os.path.abspath(args.csl)
    out_path = os.path.abspath(args.out)

    ensure_pandoc()
    validate_paths(bib_path, csl_path)
    warn_extension_mismatch(out_path, args.to)

    with tempfile.TemporaryDirectory() as tmpdir:
        in_md = os.path.join(tmpdir, "pandoc_input.md")
        build_pandoc_input(in_md, args.title, args.lang, bib_path)
        run_pandoc(in_md, csl_path, out_path, args.to)

    if not args.quiet:
        print(f"Wrote: {out_path}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
