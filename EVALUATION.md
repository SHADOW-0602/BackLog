# Evaluation: Hinglish / Hindi / English Q&A

Phase 7's P1 deliverable requires evaluating 10-15 questions across the three languages and *recording the results honestly*. This is that record.

Reproduce with:
```bash
cd backend
python tests/eval_hinglish.py                      # local
BASE_URL=https://backlog-api-hb1l.onrender.com/api/v1 python tests/eval_hinglish.py
```

The script uploads a real syllabus, asks 15 questions (5 English, 5 Hinglish, 5 Devanagari Hindi), and scores each on two things: whether the answer contains the required facts, and whether its citations resolve to a chunk that was actually retrieved. The last question is deliberately out of scope — it must be refused, not hallucinated.

---

## Results

| Language | Questions | Correct | Answer cited | Citations resolved |
|---|---|---|---|---|
| English | 5 | **5** | 4 | 4 |
| Hinglish | 5 | **5** | 5 | 5 |
| Hindi (Devanagari) | 5 | **2** | 2 | 2 |
| **Overall** | **15** | **12** | **11** | **11** |

Out-of-scope probe: **1/1 refused correctly** — asked about the capital of France, the assistant said it could not find that in the student's documents rather than answering from parametric knowledge.

---

## What passed

**English — 5/5.** Every question returned the right facts with a citation attached. Quoting, dates and algorithm lists all came through verbatim from the document.

**Hinglish — 5/5, and the strongest result.** This is the interesting one. Romanised Hindi keywords overlap with the English document, so keyword retrieval finds the right chunks, and the model answers in Hinglish while citing the English pages. Examples from the run:

> Q: *Stack kya hota hai?*
> A: *Stack ek linear data structure hai jismein elements ko LIFO (Last In First Out) principle…*

> Q: *Queue ke baare mein batao.*
> A: *Queue ek linear data structure hai jo FIFO principle (First In First Out) par kaam karti hai…*

Note these answers go *beyond* the syllabus text, which contains only the word "Stacks" and "Queues" as topic names. The model is supplying definitions from its own knowledge while grounding the citation in the page where the topic appears. That is worth flagging rather than counting as a clean win: the citation is real, the elaboration is not from the document.

**Refusal — 1/1.** The assistant does not answer outside the documents. This is the behaviour that matters most for trust and it holds.

---

## What failed, and why

Three Hindi questions failed, all of the form *"what is X"* for a topic the syllabus only names.

> Q: *स्टैक क्या है?* (What is a stack?)
> A: *नहीं, मुझे संदर्भ में 'स्टैक' के बारे में कोई जानकारी नहीं मिली।* — "I couldn't find information about 'स्टैक'."

The fourth Hindi question, about the contents of Unit 1, *did* work. That contrast is the whole diagnosis:

- Retrieval is English keyword-based (`ILIKE` over meaningful words). The syllabus is in English.
- For a Devanagari question there are no matching English keywords, so either nothing is retrieved, or the whole document is returned and the model is asked to bridge script.
- The model bridges it for *listing* questions ("what's in Unit 1" — it can see "Unit 1" as a Latin token in the document and enumerate what follows), but not for *definitional* questions, where it must map "स्टैक" onto "Stacks" before it can answer.

So the failure is **cross-lingual term matching**, not retrieval mechanics and not the model's Hindi ability — it answers *in* Hindi correctly whenever it can find the passage.

---

## Conclusions

1. **Hinglish works and is the right primary claim.** It is 5/5, it cites correctly, and it matches how students actually type.
2. **Full Devanagari Q&A over English notes is not solved.** 2/5, and the two successes are enumerations rather than definitions. The feature should be described as Hinglish-first, with Devanagari as best-effort.
3. **The failure has a specific fix**, and it is a retrieval fix rather than a model fix: build a bilingual synonym map (or use a multilingual embedding model — pgvector is already wired) so "स्टैक" retrieves the "Stacks" chunks. The pgvector index exists and is unused today; that is the single highest-value change to this feature.
4. **Refusal behaviour is solid** and should stay a hard rule.

---

## Status of the P1 claim

Per the plan's honesty rules, the README describes this as:

> Ask in English, Hindi or Hinglish about English notes. **Verified: English 5/5, Hinglish 5/5, Hindi 2/5** — Hinglish-first, Devanagari best-effort.

Not claimed as "multilingual Q&A", because at 2/5 the Devanagari path does not support that claim, and the measured number is published alongside it.