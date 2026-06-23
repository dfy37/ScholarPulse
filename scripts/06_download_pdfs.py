"""
Step 6: Download PDFs for all papers that have a reachable URL.

URL priority per paper:
  1. openAccessPdf.url  (direct publisher/OA link)
  2. https://arxiv.org/pdf/{ArXiv}  (constructed from ArXiv ID)

Skips papers with neither source.
Saves files as  {arxiv_id}.pdf  or  {sanitised_title}.pdf  into data/papers/.
Supports resume: already-downloaded files are skipped.

Usage:
    python scripts/06_download_pdfs.py
"""

import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from tqdm import tqdm

INPUT  = Path(__file__).parent.parent / "data" / "filtered_papers_dedup.json"
OUTDIR = Path(__file__).parent.parent / "data" / "papers"
OUTDIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    )
}
TIMEOUT = 30
SLEEP   = float(os.environ.get("DOWNLOAD_SLEEP", "0"))
MAX_WORKERS = int(os.environ.get("DOWNLOAD_WORKERS", "32"))


def safe_name(title: str) -> str:
    name = re.sub(r'[^\w\s-]', '', title)
    name = re.sub(r'\s+', '_', name.strip())
    return name[:80]


def pdf_url_and_name(paper: dict):
    arxiv = paper.get("externalIds", {}).get("ArXiv", "")
    direct = (paper.get("openAccessPdf") or {}).get("url", "")

    if direct:
        name = f"{arxiv}.pdf" if arxiv else f"{safe_name(paper.get('title','noname'))}.pdf"
        return direct, name
    if arxiv:
        return f"https://arxiv.org/pdf/{arxiv}", f"{arxiv}.pdf"
    return None, None


def download(url: str, dest: Path) -> str:
    """Return 'ok', 'skip' (already exists), or an error string."""
    if dest.exists() and dest.stat().st_size > 10_000:
        return "skip"
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT,
                         allow_redirects=True, stream=True)
        r.raise_for_status()
        content_type = r.headers.get("Content-Type", "")
        if "pdf" not in content_type and "octet-stream" not in content_type:
            # Some servers redirect to a login page (HTML)
            return f"bad content-type: {content_type[:60]}"
        data = b"".join(r.iter_content(chunk_size=65536))
        if len(data) < 10_000:
            return f"too small ({len(data)} bytes)"
        dest.write_bytes(data)
        return "ok"
    except Exception as e:
        return str(e)[:120]


def main():
    papers = json.loads(INPUT.read_text(encoding="utf-8"))

    tasks = []
    skipped_no_url = 0
    for p in papers:
        url, name = pdf_url_and_name(p)
        if url:
            tasks.append((p.get("title", ""), url, OUTDIR / name))
        else:
            skipped_no_url += 1

    print(f"Papers with URL: {len(tasks)}  |  no URL (skipped): {skipped_no_url}")

    ok = skip = fail = 0
    bar = tqdm(total=len(tasks), unit="paper", dynamic_ncols=True)
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(download, url, dest): (title, dest) for title, url, dest in tasks}
        for future in as_completed(futures):
            _, dest = futures[future]
            status = future.result()
            if status == "ok":
                ok += 1
            elif status == "skip":
                skip += 1
            else:
                fail += 1
            bar.update(1)
            bar.set_postfix_str(f"ok={ok} skip={skip} fail={fail}")
            if SLEEP:
                time.sleep(SLEEP)
    bar.close()
    print(f"\nDone. downloaded={ok}  already_had={skip}  failed={fail}")


if __name__ == "__main__":
    main()
