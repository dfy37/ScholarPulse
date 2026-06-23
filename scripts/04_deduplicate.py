"""
Step 4: Deduplicate raw_papers.json and write deduplicated_papers.json.

Two records are duplicates when they share any stable identifier:
  1. DOI
  2. ArXiv ID
  3. Normalized title

Matching is transitive. For example, a DOI-only match can connect two records
whose titles differ, while one of those records can connect to a third record
by title.
"""

import json
import re
from pathlib import Path

INPUT = Path(__file__).parent.parent / "data" / "progress" / "raw_papers.json"
OUTPUT = Path(__file__).parent.parent / "data" / "progress" / "deduplicated_papers.json"


def normalize_title(title: str) -> str:
    title = title.casefold()
    title = re.sub(r"[^\w\s]", "", title)
    return re.sub(r"\s+", " ", title).strip()


def identity_keys(paper: dict) -> list[str]:
    ext = paper.get("externalIds") or {}
    keys = []

    doi = (ext.get("DOI") or "").strip().lower()
    if doi:
        keys.append(f"doi:{doi.removeprefix('https://doi.org/')}")

    arxiv = (ext.get("ArXiv") or "").strip().lower()
    if arxiv:
        keys.append(f"arxiv:{arxiv.removeprefix('https://arxiv.org/abs/')}")

    title = normalize_title(paper.get("title") or "")
    if title:
        keys.append(f"title:{title}")

    if not keys:
        keys.append(f"paper:{paper.get('paperId', '')}")
    return keys


def preferred_key(group: list[dict]) -> str:
    keys = {key for paper in group for key in identity_keys(paper)}
    for prefix in ("doi:", "arxiv:", "title:", "paper:"):
        candidates = sorted(key for key in keys if key.startswith(prefix))
        if candidates:
            return candidates[0]
    raise ValueError("Duplicate group has no identity key")


def merge_group(group: list[dict]) -> dict:
    canonical = dict(max(
        group,
        key=lambda paper: (
            paper.get("citationCount") or 0,
            sum(value not in (None, "", [], {}) for value in paper.values()),
        ),
    ))

    all_fetched_authors = set()
    all_authors = {}
    external_ids = {}
    for paper in group:
        all_fetched_authors.update(paper.get("fetched_for_authors") or [])
        for author in paper.get("authors") or []:
            key = author.get("authorId") or author.get("name")
            if key:
                all_authors[key] = author
        external_ids.update({
            key: value
            for key, value in (paper.get("externalIds") or {}).items()
            if value
        })
        for field in (
            "title", "year", "venue", "publicationDate", "abstract",
            "openAccessPdf",
        ):
            if not canonical.get(field) and paper.get(field):
                canonical[field] = paper[field]

    canonical["externalIds"] = external_ids
    canonical["authors"] = list(all_authors.values())
    canonical["fetched_for_authors"] = sorted(all_fetched_authors)
    canonical["dedup_key"] = preferred_key(group)
    canonical["merged_paper_ids"] = sorted({
        paper.get("paperId") for paper in group if paper.get("paperId")
    })
    return canonical


def deduplicate(papers: list[dict]) -> list[dict]:
    parents = list(range(len(papers)))

    def find(index: int) -> int:
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def union(left: int, right: int) -> None:
        left_root = find(left)
        right_root = find(right)
        if left_root != right_root:
            parents[right_root] = left_root

    key_owner = {}
    for index, paper in enumerate(papers):
        for key in identity_keys(paper):
            owner = key_owner.setdefault(key, index)
            union(index, owner)

    groups = {}
    for index, paper in enumerate(papers):
        groups.setdefault(find(index), []).append(paper)

    deduped = [merge_group(group) for group in groups.values()]
    deduped.sort(key=lambda paper: paper.get("citationCount") or 0, reverse=True)
    return deduped


def main():
    papers = json.loads(INPUT.read_text(encoding="utf-8"))
    print(f"Input: {len(papers)} papers")

    deduped = deduplicate(papers)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(deduped, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Output: {len(deduped)} unique papers -> {OUTPUT}")
    print(f"Removed {len(papers) - len(deduped)} duplicates")


if __name__ == "__main__":
    main()
