"""P1 deliverable: evaluate Hinglish / Hindi / English Q&A and record results honestly.

The plan's Phase 7 requires evaluating 10-15 sample questions across the three
languages and recording the outcome rather than assuming it works. This is the
script that does it.

Usage:
    cd backend
    python tests/eval_hinglish.py                 # local backend on :8000
    BASE_URL=https://... python tests/eval_hinglish.py
"""

import asyncio
import os
import re
import time
from dataclasses import dataclass
from typing import List

import fitz
import httpx

RAW_BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
BASE = RAW_BASE if RAW_BASE.endswith("/api/v1") else RAW_BASE + "/api/v1"
EMAIL = f"eval-{int(time.time())}@backlog.com"
PASSWORD = "TestPass123!"

SYLLABUS = """CS201 DATA STRUCTURES
Unit 1: Arrays and Linked Lists
Topics: Arrays, Stacks, Queues, Linked Lists, Time Complexity Analysis
Unit 2: Trees
Topics: Binary Trees, BST, AVL Trees, Heaps, Tree Traversals
Unit 3: Graphs
Topics: BFS, DFS, Dijkstra Shortest Path, Minimum Spanning Tree, Topological Sort
Mid Semester Examination on 2026-12-22
End Semester Examination on 2027-01-15
"""

# 15 questions: 5 English, 5 Hinglish, 5 Devanagari Hindi.
# `keywords` are words that MUST appear in the answer for it to count as correct
# (checked case-insensitively, since the model may answer in any of the 3 langs).
EVAL_SET = [
    # ---- English -------------------------------------------------------
    dict(q="What data structures are covered in Unit 1?",
         expect="en", keywords=["arrays", "linked lists"]),
    dict(q="Which tree traversal algorithms are listed?",
         expect="en", keywords=["traversal"]),
    dict(q="What graph algorithms are in the syllabus?",
         expect="en", keywords=["graph", "dijkstra", "bfs", "dfs"]),
    dict(q="What is the mid semester examination date?",
         expect="en", keywords=["2026-12-22"]),
    # ---- Hinglish -------------------------------------------------------
    dict(q="Unit 1 mein kaun kaun se data structures hain?",
         expect="hinglish", keywords=["array", "linked"]),
    dict(q="Stack kya hota hai?",
         expect="hinglish", keywords=["stack"]),
    dict(q="Queue ke baare mein batao.",
         expect="hinglish", keywords=["queue"]),
    dict(q="Kaun se graph algorithms covered hain?",
         expect="hinglish", keywords=["dijkstra", "bfs", "dfs", "graph"]),
    dict(q="Mid semester exam kab hai?",
         expect="hinglish", keywords=["2026-12-22"]),
    # ---- Devanagari Hindi ------------------------------------------------
    dict(q="यूनिट 1 में कौन कौन से डेटा स्ट्रक्चर हैं?",
         expect="hi", keywords=["array", "linked"]),
    dict(q="स्टैक क्या है?",
         expect="hi", keywords=["stack"]),
    dict(q="क्यू के बारे में बताओ।",
         expect="hi", keywords=["queue"]),
    dict(q="कौन से ग्राफ एल्गोरिद्म हैं?",
         expect="hi", keywords=["dijkstra", "bfs", "dfs", "graph"]),
    dict(q="मिड सेमेस्टर परीक्षा कब है?",
         expect="hi", keywords=["2026-12-22"]),
    # ---- Out of scope: the honest-answer probe --------------------------
    dict(q="What is the capital of France?",
         expect="en", keywords=[]),  # must refuse, not hallucinate
]

DEVANAGARI = re.compile(r"[\u0900-\u097F]")


def pdf(text: str) -> bytes:
    d = fitz.open()
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    d.new_page(width=520, height=700)
    y = 50
    for ln in lines[:20]:
        d[-1].insert_text((40, y), ln, fontsize=11)
        y += 20
    out = d.tobytes()
    d.close()
    return out


@dataclass
class Row:
    q: str
    lang: str
    expect: str
    answer: str = ""
    citations: int = 0
    resolved: int = 0
    insufficient: bool = False
    correct: bool = False
    refused: bool = False
    notes: str = ""


def normalise(s: str) -> str:
    s = s.lower()
    for ch in "?!.,":
        s = s.replace(ch, " ")
    return re.sub(r"\s+", " ", s).strip()


HINGLISH_MARKERS = {
    "kya", "hai", "kaun", "kaunse", "kaunsi", "mein", "me", "kab", "batao",
    "bata", "ke", "ka", "ki", "aur", "nahi", "nahin", "hain", "karte",
    "hoti", "hota", "wala", "wali", "se", "ko",
}


def classify(question: str) -> str:
    """en / hinglish / hi — Devanagari means Hindi, romanised markers mean Hinglish."""
    if DEVANAGARI.search(question):
        return "hi"
    words = set(re.findall(r"[a-z]+", question.lower()))
    return "hinglish" if words & HINGLISH_MARKERS else "en"


async def setup(c: httpx.AsyncClient) -> str:
    await c.post(f"{BASE}/auth/signup",
                 json={"email": EMAIL, "password": PASSWORD, "full_name": "Eval"})
    tok = (await c.post(f"{BASE}/auth/login",
                        json={"email": EMAIL, "password": PASSWORD})).json()["access_token"]
    H = {"Authorization": f"Bearer {tok}"}

    r = await c.post(f"{BASE}/documents/upload",
                     files={"file": ("s.pdf", pdf(SYLLABUS), "application/pdf")},
                     data={"document_type": "syllabus"}, headers=H)
    doc_id = r.json()["id"]

    ext = None
    for _ in range(20):
        await c.post(f"{BASE}/jobs/process?limit=5")
        g = await c.get(f"{BASE}/documents/{doc_id}/extraction", headers=H)
        if g.status_code == 200:
            ext = g.json()
            break
        await asyncio.sleep(4)

    await c.post(f"{BASE}/documents/{doc_id}/review", headers=H, json={
        "confirmed_subject": ext["subject"],
        "confirmed_units": ext["units"], "confirmed_events": ext["events"]})
    subs = (await c.get(f"{BASE}/subjects", headers=H)).json()
    return [s for s in subs if s["code"] == "CS201"][-1]["id"]


async def ask(c: httpx.AsyncClient, H: dict, sid: str, q: str) -> dict:
    r = await c.post(f"{BASE}/assistant/ask", headers=H,
                     json={"question": q, "subject_id": sid})
    if r.status_code != 200:
        return {"error": r.text[:120]}
    return r.json()


async def main():
    rows: List[Row] = []
    async with httpx.AsyncClient(timeout=300) as c:
        sid = await setup(c)
        H = {"Authorization": f"Bearer {(await c.post(f'{BASE}/auth/login', json={'email': EMAIL, 'password': PASSWORD})).json()['access_token']}"}
        print(f"subject {sid[:8]}  ·  {len(EVAL_SET)} questions\n")

        for item in EVAL_SET:
            q = item["q"]
            a = await ask(c, H, sid, q)
            row = Row(q=q, lang=classify(q), expect=item["expect"], answer=a.get("answer", ""))
            row.insufficient = bool(a.get("insufficient_context"))
            row.citations = len(a.get("citations", []))
            row.resolved = sum(1 for cit in a.get("citations", []) if cit.get("chunk_id"))

            ans = normalise(row.answer)
            if not item["keywords"]:
                # The out-of-scope probe: correct behaviour is a refusal.
                row.refused = row.insufficient or "couldn't find" in ans or "cannot find" in ans
                row.correct = row.refused
            else:
                row.correct = all(k in ans for k in item["keywords"])
                if row.correct:
                    row.notes = "all keywords present"
                else:
                    missing = [k for k in item["keywords"] if k not in ans]
                    row.notes = f"missing: {', '.join(missing)}"

            rows.append(row)
            print(f"{row.lang:8} {'ok ' if row.correct else 'BAD'} cites={row.citations} "
                  f"resolved={row.resolved}  {q[:44]}")
            print(f"         → {row.answer[:110]}")

    # ---- results table -------------------------------------------------
    by_lang = {}
    for r in rows:
        by_lang.setdefault(r.lang, []).append(r)

    print("\n" + "=" * 62)
    print(f"{'language':10} {'n':>3} {'correct':>9} {'cited':>7} {'resolved':>9}")
    print("-" * 62)
    for lang in ("en", "hinglish", "hi"):
        rs = by_lang.get(lang, [])
        if not rs:
            continue
        correct = sum(1 for r in rs if r.correct)
        cited = sum(1 for r in rs if r.citations > 0)
        resolved = sum(1 for r in rs if r.resolved > 0)
        print(f"{lang:10} {len(rs):>3} {correct:>9} {cited:>7} {resolved:>9}")
    print("=" * 62)

    total = len(rows)
    total_correct = sum(1 for r in rows if r.correct)
    total_cited = sum(1 for r in rows if r.citations > 0)
    total_resolved = sum(1 for r in rows if r.resolved > 0)
    refusals = [r for r in rows if r.refused]
    print(f"\nOVERALL  {total_correct}/{total} correct · "
          f"{total_cited}/{total} cited · {total_resolved}/{total} resolvable")
    print(f"out-of-scope refusals: {len(refusals)}/1")

    print("\nWhat actually failed:")
    for r in rows:
        if not r.correct:
            print(f"  [{r.lang}] {r.q}")
            print(f"          {r.notes}")


if __name__ == "__main__":
    asyncio.run(main())