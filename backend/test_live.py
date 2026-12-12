"""Full production E2E against the deployed Render backend + live Supabase."""
import asyncio
import sys
import time
sys.path.insert(0, 'C:\\Apps\\Contributions\\BackLog\\backend')

import fitz
import httpx

BASE = "https://backlog-api-hb1l.onrender.com/api/v1"
EMAIL = f"live-{int(time.time())}@backlog.com"
PASSWORD = "TestPass123!"
REF = str(int(time.time()))[-5:]

SYLLABUS = """CS301 OPERATING SYSTEMS
Unit 1: Introduction
Topics: OS Structure, System Calls, Process Concepts
Unit 2: CPU Scheduling
Topics: Scheduling Criteria, FCFS, SJF, Round Robin, Priority Scheduling
Unit 3: Memory Management
Topics: Paging, Segmentation, Virtual Memory, Page Replacement
Mid Semester Examination on 2026-12-22
End Semester Examination on 2027-01-15
Assignment 1 due 2026-12-18
"""

PAPER = """CS301 PREVIOUS YEAR QUESTION PAPER 2024
Q1. Explain process concepts and process states. [5 marks]
Q2. Compare FCFS and SJF scheduling algorithms. [10 marks]
Q3. What is round robin scheduling? Discuss time quantum. [5 marks]
Q4. Explain paging in detail. [10 marks]
Q5. Describe page replacement algorithms. [10 marks]
"""


def pdf(text, pages=2):
    d = fitz.open()
    lines = [l for l in text.strip().splitlines() if l.strip()]
    per = max(1, len(lines) // pages)
    for i in range(pages):
        d.new_page(width=520, height=700)
        y = 50
        for line in lines[i * per:(i + 1) * per]:
            d[-1].insert_text((40, y), line.strip(), fontsize=11)
            y += 20
    out = d.tobytes()
    d.close()
    return out


async def poll_extraction(c, doc_id, H, label):
    for _ in range(25):
        r = await c.post(f"{BASE}/jobs/process?limit=5")
        g = await c.get(f"{BASE}/documents/{doc_id}/extraction", headers=H)
        if g.status_code == 200:
            return g.json()
        await asyncio.sleep(6)
    print(f"  !! {label} never became ready")
    return None


async def main():
    ok = fail = 0

    def check(name, cond, extra=""):
        nonlocal ok, fail
        if cond:
            ok += 1
            print(f"  PASS  {name} {extra}")
        else:
            fail += 1
            print(f"  FAIL  {name} {extra}")

    async with httpx.AsyncClient(timeout=300) as c:
        print("== AUTH ==")
        r = await c.post(f"{BASE}/auth/signup",
                         json={"email": EMAIL, "password": PASSWORD, "full_name": "Live"})
        check("signup", r.status_code == 201, f"({r.status_code})")
        r = await c.post(f"{BASE}/auth/login", json={"email": EMAIL, "password": PASSWORD})
        check("login", r.status_code == 200, f"({r.status_code})")
        H = {"Authorization": f"Bearer {r.json()['access_token']}"}
        me = await c.get(f"{BASE}/auth/me", headers=H)
        check("GET /auth/me (JWKS verify)", me.status_code == 200, f"({me.status_code})")

        print("== SUBJECTS ==")
        r = await c.post(f"{BASE}/subjects", headers=H, json={"name": "Temp", "code": "TMP"})
        check("create subject", r.status_code == 201, f"({r.status_code})")
        subs = (await c.get(f"{BASE}/subjects", headers=H)).json()
        check("list subjects", isinstance(subs, list), f"({len(subs)})")

        print("== DOCUMENT INGESTION ==")
        r = await c.post(f"{BASE}/documents/upload",
                         files={"file": ("syllabus.pdf", pdf(SYLLABUS), "application/pdf")},
                         data={"document_type": "syllabus"}, headers=H)
        check("upload syllabus", r.status_code == 201, f"({r.status_code})")
        doc_id = r.json().get("id")
        ext = await poll_extraction(c, doc_id, H, "syllabus")
        check("AI extraction completed", ext is not None)
        if ext:
            n_topics = sum(len(u["topics"]) for u in ext["units"])
            check("subject extracted", bool(ext["subject"]["name"]), f"({ext['subject']['name']})")
            check("topics extracted", n_topics >= 5, f"({n_topics} topics)")
            check("events extracted", len(ext["events"]) >= 2, f"({len(ext['events'])} events)")
            check("page numbers present",
                  all(t["source_pages"] for u in ext["units"] for t in u["topics"]))

            print("== HUMAN CONFIRMATION ==")
            r = await c.post(f"{BASE}/documents/{doc_id}/review", headers=H, json={
                "confirmed_subject": ext["subject"],
                "confirmed_units": ext["units"], "confirmed_events": ext["events"]})
            check("confirm extraction", r.status_code == 200, f"({r.status_code})")

            subs = (await c.get(f"{BASE}/subjects", headers=H)).json()
            subject = [s for s in subs if s["code"] == "CS301"][-1]
            sid = subject["id"]
            units = (await c.get(f"{BASE}/subjects/{sid}/units", headers=H)).json()
            topics = [t for u in units for t in u["topics"]]
            check("units persisted", len(units) >= 3, f"({len(units)} units)")
            check("topics persisted", len(topics) >= 8, f"({len(topics)} topics)")

            print("== PLANNER ==")
            from datetime import date
            r = await c.post(f"{BASE}/planner/generate", headers=H, json={
                "constraints": {
                    "daily_hours": {"monday": 3, "tuesday": 3, "wednesday": 3,
                                    "thursday": 3, "friday": 3, "saturday": 2, "sunday": 2},
                    "preferred_windows": [{"start": "09:00", "end": "12:00", "days": [0, 1, 2, 3, 4]}],
                    "semester_start": "2026-12-14", "semester_end": "2027-01-12",
                    "existing_commitments": [],
                }, "subject_ids": [sid], "regenerate_only_remaining": True})
            plan = r.json() if r.status_code == 200 else {}
            check("generate plan", r.status_code == 200, f"({r.status_code}, {len(plan.get('tasks', []))} tasks)")
            check("no overlaps", not plan.get("conflicts"), f"({len(plan.get('conflicts', []))})")

            tasks = (await c.get(f"{BASE}/planner/tasks", headers=H)).json()
            check("tasks persisted", len(tasks) > 0, f"({len(tasks)})")
            if tasks:
                r = await c.patch(f"{BASE}/planner/tasks/{tasks[0]['id']}", headers=H,
                                  json={"status": "completed"})
                check("mark task complete", r.status_code == 200, f"({r.status_code})")
                r = await c.post(f"{BASE}/planner/replan", headers=H,
                                 json={"reason": f"notice {REF}"})
                check("replan", r.status_code == 200, f"({r.status_code})")
                after = (await c.get(f"{BASE}/planner/tasks", headers=H)).json()
                kept = [t for t in after if t["status"] == "completed"]
                check("completed work preserved", len(kept) >= 1, f"({len(kept)} of {len(after)})")

            print("== RISK ENGINE ==")
            risk = (await c.get(f"{BASE}/planner/risk", headers=H)).json()
            check("risk summary", isinstance(risk, list) and len(risk) > 0, f"({len(risk)})")
            check("risk has reason codes + action",
                  all("reason_codes" in x and "recommended_action" in x for x in risk))

            print("== GROUNDED Q&A ==")
            r = await c.post(f"{BASE}/assistant/ask", headers=H,
                             json={"question": "What topics are in Unit 2?", "subject_id": sid})
            ans = r.json() if r.status_code == 200 else {}
            check("assistant answers", r.status_code == 200, f"({r.status_code})")
            check("answer has content", bool(ans.get("answer")))
            check("citations present", len(ans.get("citations", [])) > 0,
                  f"({len(ans.get('citations', []))})")

            print("== PANIC MODE ==")
            conf = [{"topic_id": t["id"], "confidence": i % 3, "estimated_hours": 2.0}
                    for i, t in enumerate(topics)]
            r = await c.post(f"{BASE}/panic-mode/triage", headers=H, json={
                "exam_date": "2026-12-22",
                "daily_hours": {"2026-12-20": 6.0, "2026-12-21": 6.0},
                "topics": conf})
            pm = r.json() if r.status_code == 200 else {}
            check("panic triage", r.status_code == 200, f"({r.status_code})")
            buckets = {b["label"]: b for b in pm.get("buckets", [])}
            check("three buckets", len(buckets) == 3, f"({list(buckets)})")
            must = buckets.get("must_do", {}).get("total_hours", 0)
            avail = pm.get("total_available_hours", 0)
            check("must-do within capacity", must <= avail, f"({must}h <= {avail}h)")
            check("every topic has a reason",
                  all(t["reason"] for b in pm.get("buckets", []) for t in b["topics"]))

            print("== PYQ HEATMAP ==")
            r = await c.post(f"{BASE}/documents/upload",
                             files={"file": ("paper2024.pdf", pdf(PAPER), "application/pdf")},
                             data={"document_type": "past_paper", "subject_id": sid}, headers=H)
            check("upload past paper", r.status_code == 201, f"({r.status_code})")
            pid = r.json().get("id")
            await poll_extraction(c, pid, H, "paper")
            hm = (await c.get(f"{BASE}/papers/heatmap/{sid}", headers=H)).json()
            check("heatmap generated", len(hm.get("heatmap", [])) > 0,
                  f"({hm.get('papers_analyzed')} papers, {len(hm.get('heatmap', []))} topics)")
            w = (await c.get(f"{BASE}/papers/weights/{sid}", headers=H)).json()["weights"]
            check("weights computed", len(w) > 0, f"({len(w)})")

            r2 = await c.post(f"{BASE}/panic-mode/triage", headers=H, json={
                "exam_date": "2026-12-22",
                "daily_hours": {"2026-12-20": 6.0, "2026-12-21": 6.0},
                "topics": [{**t, "confidence": 1} for t in conf], "pyq_weights": w})
            b2 = {b["label"]: b for b in r2.json().get("buckets", [])}
            m2 = b2.get("must_do", {}).get("total_hours", 0)
            check("panic mode + PYQ weights", r2.status_code == 200 and m2 <= avail,
                  f"(must-do {m2}h <= {avail}h)")

            print("== CHANGE RADAR ==")
            r = await c.post(f"{BASE}/change-radar/parse", headers=H, json={
                "notice_text": f"Notice {REF}: The mid semester examination for CS301 "
                               "Operating Systems is rescheduled from 22 December to "
                               "29 December 2026."})
            prop = r.json() if r.status_code == 200 else {}
            changes = prop.get("proposed_changes", [])
            check("notice parsed", r.status_code == 200, f"({r.status_code})")
            check("changes detected", len(changes) > 0, f"({len(changes)})")
            matched = [i for i, ch in enumerate(changes) if ch["status"] == "matched"]
            check("event matched", len(matched) > 0, f"({len(matched)}/{len(changes)})")
            r = await c.get(f"{BASE}/change-radar/proposals/{prop['id']}/diff", headers=H)
            check("diff generated", r.status_code == 200, f"({r.status_code})")
            if matched:
                r = await c.post(f"{BASE}/change-radar/proposals/{prop['id']}/approve",
                                 headers=H, json={"change_proposal_id": prop["id"],
                                                   "approvals": [{"parsed_change_index": i,
                                                                  "action": "approve"}
                                                                 for i in matched]})
                check("approve applied", r.status_code == 200, f"({len(r.json())} log entries)")
            evs = (await c.get(f"{BASE}/planner/events", headers=H)).json()
            check("event date updated", any(e["date"] == "2026-12-29" for e in evs),
                  f"({[(e['title'], e['date']) for e in evs]})")
            log = (await c.get(f"{BASE}/change-radar/log", headers=H)).json()
            check("change logged", len(log) > 0, f"({len(log)})")

            print("== JOBS ==")
            st = (await c.get(f"{BASE}/jobs/status", headers=H)).json()
            check("jobs status", "queued" in st, f"({st})")

    print(f"\n{'=' * 46}")
    print(f"  PRODUCTION E2E: {ok} passed, {fail} failed")
    print(f"{'=' * 46}")
    if fail == 0:
        print("  Full stack live: Vercel -> Render -> Supabase -> NVIDIA NIM")


asyncio.run(main())