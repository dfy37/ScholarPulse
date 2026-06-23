"""Step 3: Fetch top-cited and recent papers from OpenAlex."""
import json
import time
from pathlib import Path
import requests

ROOT=Path(__file__).parent.parent
INPUT=ROOT/"data"/"progress"/"author_ids.json"
OUTPUT=ROOT/"data"/"progress"/"raw_papers.json"
API="https://api.openalex.org/works"
TOP_N=50
SLEEP=0.15
SELECT="id,title,publication_year,publication_date,doi,ids,authorships,cited_by_count,abstract_inverted_index,open_access,best_oa_location,primary_location"

def abstract_text(inv):
    if not inv: return None
    pairs=[]
    for word,positions in inv.items():
        for pos in positions: pairs.append((pos,word))
    return " ".join(w for _,w in sorted(pairs))

def ext_ids(w):
    ids=w.get("ids") or {}; out={}
    doi=w.get("doi") or ids.get("doi")
    if doi: out["DOI"]=doi.replace("https://doi.org/","")
    arxiv=ids.get("arxiv")
    if arxiv: out["ArXiv"]=arxiv.rsplit("/",1)[-1]
    return out

def convert(w, fetched_for):
    loc=w.get("primary_location") or {}; source=loc.get("source") or {}; best=w.get("best_oa_location") or {}
    authors=[]
    for x in (w.get("authorships") or []):
        a=x.get("author") or {}; authors.append({"authorId":(a.get("id") or "").rsplit("/",1)[-1],"name":a.get("display_name","")})
    pdf=best.get("pdf_url") or best.get("landing_page_url")
    return {"paperId":w["id"].rsplit("/",1)[-1],"title":w.get("title"),"year":w.get("publication_year"),"venue":source.get("display_name", ""),"publicationDate":w.get("publication_date"),"abstract":abstract_text(w.get("abstract_inverted_index")),"citationCount":w.get("cited_by_count",0),"externalIds":ext_ids(w),"authors":authors,"openAccessPdf":{"url":pdf} if pdf else None,"fetched_for_authors":[fetched_for],"source":"openalex"}

def author_ids(author):
    ids = author.get("authorIds") or []
    if isinstance(ids, str):
        ids = [ids]
    primary = author.get("authorId")
    if primary:
        ids = [primary, *ids]
    seen = set()
    return [aid for aid in ids if aid and not (aid in seen or seen.add(aid))]

def fetch(aid, sort):
    params={"filter":f"author.id:{aid}","sort":sort,"per-page":TOP_N,"select":SELECT}
    for attempt in range(5):
        r=requests.get(API,params=params,timeout=45)
        if r.status_code==429: time.sleep(2**attempt); continue
        r.raise_for_status(); return r.json().get("results",[])
    raise RuntimeError("OpenAlex rate limit retries exhausted")

def main():
    authors=json.loads(INPUT.read_text(encoding="utf-8")); papers={}; skipped=0
    for i,a in enumerate(authors,1):
        aids=author_ids(a); name=a["name"]
        if not aids: print(f"[{i}/{len(authors)}] SKIP {name}"); skipped+=1; continue
        ids_text = ", ".join(aids)
        print(f"[{i}/{len(authors)}] {name} ({ids_text})",flush=True)
        works=[]
        for aid in aids:
            try: works.extend(fetch(aid,"cited_by_count:desc")+fetch(aid,"publication_date:desc"))
            except Exception as e: print(f"  ERROR {aid}: {e}")
        for w in works:
            p=convert(w,name); pid=p["paperId"]
            if pid in papers: papers[pid]["fetched_for_authors"]=sorted(set(papers[pid]["fetched_for_authors"]+[name]))
            else: papers[pid]=p
        print(f"  fetched={len(works)} unique_total={len(papers)}",flush=True); time.sleep(SLEEP)
    OUTPUT.parent.mkdir(parents=True,exist_ok=True); OUTPUT.write_text(json.dumps(list(papers.values()),ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Done: unique={len(papers)} skipped_authors={skipped}")
if __name__ == "__main__": main()
