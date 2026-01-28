#!/usr/bin/env python3
import argparse
import os
import re
import sys
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

import bibtexparser
import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bundle topic BibTeX files with deterministic deduplication."
    )
    parser.add_argument(
        "--config",
        default="bundle.yaml",
        help="Path to bundle.yaml (default: bundle.yaml)",
    )
    parser.add_argument(
        "--topics-root",
        default=os.path.join("bib", "topics"),
        help="Root directory for topic BibTeX files (default: bib/topics)",
    )
    parser.add_argument(
        "--bundles-root",
        default=os.path.join("bib", "bundles"),
        help="Output directory for bundle BibTeX files (default: bib/bundles)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress summary output",
    )
    return parser.parse_args()


def load_bundle_yaml(path: str) -> Dict[str, Dict[str, List[str]]]:
    if not os.path.isfile(path):
        raise SystemExit(f"Bundle config not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    bundles = data.get("bundles")
    if not isinstance(bundles, dict):
        raise SystemExit("Invalid bundle.yaml: 'bundles' must be a mapping.")
    return bundles


def resolve_topic_bib_path(topics_root: str, topic_path: str) -> str:
    bib_path = os.path.join(topics_root, f"{topic_path}.bib")
    if not os.path.isfile(bib_path):
        raise SystemExit(f"Topic BibTeX file not found: {bib_path}")
    return bib_path


def parse_bib_file(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8") as f:
        parser = bibtexparser.bparser.BibTexParser(common_strings=True)
        bib = bibtexparser.load(f, parser=parser)
    return bib.entries or []


def normalize_text(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[{}]", " ", value)
    value = re.sub(r"[^a-z0-9\s]+", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def extract_doi(entry: Dict[str, str]) -> Optional[str]:
    doi = entry.get("doi") or entry.get("DOI")
    if not doi:
        return None
    doi = doi.strip().lower()
    doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", doi)
    doi = doi.strip()
    return doi or None


ARXIV_ID_PATTERN = re.compile(
    r"(?:arxiv:)?(?P<id>(\d{4}\.\d{4,5})|([a-z\-]+/\d{7}))",
    re.IGNORECASE,
)


def extract_arxiv_id(entry: Dict[str, str]) -> Optional[str]:
    candidates = [
        entry.get("eprint"),
        entry.get("url"),
        entry.get("journal"),
    ]
    for value in candidates:
        if not value:
            continue
        match = ARXIV_ID_PATTERN.search(value)
        if match:
            return match.group("id")
    return None


def first_author_last_name(author_field: str) -> str:
    if not author_field:
        return ""
    first_author = author_field.split(" and ")[0].strip()
    if "," in first_author:
        return normalize_text(first_author.split(",")[0])
    parts = first_author.split()
    return normalize_text(parts[-1]) if parts else ""


def fallback_fingerprint(entry: Dict[str, str]) -> str:
    title = normalize_text(entry.get("title", ""))
    year = normalize_text(entry.get("year", ""))
    first_last = first_author_last_name(entry.get("author", ""))
    return f"{title}|{year}|{first_last}"


def compute_fingerprint(entry: Dict[str, str]) -> str:
    doi = extract_doi(entry)
    if doi:
        return f"doi:{doi}"
    arxiv = extract_arxiv_id(entry)
    if arxiv:
        return f"arxiv:{arxiv.lower()}"
    return f"fallback:{fallback_fingerprint(entry)}"


def populated_field_count(entry: Dict[str, str]) -> int:
    count = 0
    for key, value in entry.items():
        if key in {"ID", "ENTRYTYPE"}:
            continue
        if isinstance(value, str) and value.strip():
            count += 1
    return count


def deduplicate_entries(
    entries: List[Dict[str, str]],
    topic_index: List[int],
) -> Tuple[List[Dict[str, str]], Dict[str, int]]:
    selected: Dict[str, Dict[str, str]] = {}
    selected_topic_order: Dict[str, int] = {}
    conflicts_resolved = 0
    deduped = 0

    for entry, order in zip(entries, topic_index):
        fingerprint = compute_fingerprint(entry)
        if fingerprint not in selected:
            selected[fingerprint] = entry
            selected_topic_order[fingerprint] = order
            continue

        deduped += 1
        existing = selected[fingerprint]
        existing_count = populated_field_count(existing)
        current_count = populated_field_count(entry)

        if current_count > existing_count:
            selected[fingerprint] = entry
            selected_topic_order[fingerprint] = order
            conflicts_resolved += 1
        elif current_count == existing_count:
            if order < selected_topic_order[fingerprint]:
                selected[fingerprint] = entry
                selected_topic_order[fingerprint] = order
                conflicts_resolved += 1

    stats = {
        "unique": len(selected),
        "deduped": deduped,
        "conflicts": conflicts_resolved,
    }
    return list(selected.values()), stats


def sort_entries(entries: List[Dict[str, str]]) -> List[Dict[str, str]]:
    def sort_key(entry: Dict[str, str]) -> Tuple[str, str, str]:
        return (
            entry.get("ID", "").lower(),
            entry.get("year", ""),
            entry.get("title", "").lower(),
        )

    return sorted(entries, key=sort_key)


def write_bundle(path: str, entries: List[Dict[str, str]]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    db = bibtexparser.bibdatabase.BibDatabase()
    db.entries = entries
    writer = bibtexparser.bwriter.BibTexWriter()
    writer.indent = "  "
    writer.order_entries_by = None
    with open(path, "w", encoding="utf-8") as f:
        f.write(writer.write(db))


def main() -> None:
    args = parse_args()
    bundles = load_bundle_yaml(args.config)

    for bundle_name, bundle_def in bundles.items():
        topics = bundle_def.get("topics")
        if not isinstance(topics, list):
            raise SystemExit(f"Invalid bundle '{bundle_name}': 'topics' must be a list.")

        input_entries: List[Dict[str, str]] = []
        topic_order: List[int] = []
        input_count = 0
        topic_counter = 0

        for topic in topics:
            bib_path = resolve_topic_bib_path(args.topics_root, topic)
            entries = parse_bib_file(bib_path)
            input_count += len(entries)
            input_entries.extend(entries)
            topic_order.extend([topic_counter] * len(entries))
            topic_counter += 1

        unique_entries, stats = deduplicate_entries(input_entries, topic_order)
        sorted_entries = sort_entries(unique_entries)

        out_path = os.path.join(args.bundles_root, f"{bundle_name}.bib")
        write_bundle(out_path, sorted_entries)

        if not args.quiet:
            print(
                f"[{bundle_name}] input={input_count}, unique={stats['unique']}, "
                f"deduped={stats['deduped']}, conflicts={stats['conflicts']}"
            )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
