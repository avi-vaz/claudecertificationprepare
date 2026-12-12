#!/usr/bin/env python3
"""Parse the three CCDV-F PDFs into data/questions.json and data/questions.js.
Question/option/explanation text is copied verbatim from the PDFs (only
line-wrap whitespace and page footers are normalised).
Usage: python3 tools/build_questions.py   (needs `pdftotext` from poppler)
"""
import json, re, subprocess, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "source_pdfs"
FILES = {
    "Purcell": ("1784425506971__1__pdf_1163.pdf", "Matthew Purcell Full Set"),
    "A": ("CCDV-F_Practice_Exam_Set_A__1___1__pdf_8589.pdf", "Practice Set A"),
    "B": ("CCDV-F_Practice_Exam_Set_B__1___1__pdf_0072-1.pdf", "Practice Set B"),
}
DOMAINS = ["Agents and Workflows", "Applications and Integration", "Claude Code",
           "Eval, Testing, and Debugging", "Model Selection and Optimization",
           "Prompt and Context Engineering", "Security and Safety", "Tools and MCPs"]

def text_of(name):
    out = subprocess.run(["pdftotext", str(SRC / name), "-"], capture_output=True, text=True, check=True).stdout
    out = out.replace("\u200b", "").replace("\f", "\n")
    lines = []
    for ln in out.split("\n"):
        s = ln.strip()
        if re.match(r"^CCDV-F Practice Questions", s): continue
        if re.match(r"^\d+$", s): continue                      # bare page numbers
        if re.match(r"^Practice Set [AB] — Questions", s): continue
        lines.append(s)
    return lines

def join(lines):
    return re.sub(r"\s+", " ", " ".join(l for l in lines if l)).strip()

def split_explanation(lines):
    """-> (rationale, why_not or None); 'Why not the others:' paragraph kept verbatim."""
    txt = "\n".join(lines)
    parts = re.split(r"\n(?=Why not the others:)", txt, maxsplit=1)
    rat = join(parts[0].split("\n"))
    why = join(parts[1].split("\n")) if len(parts) > 1 else None
    return rat, why

def parse_options(block_lines, opt_re):
    """block_lines: lines from question start. returns (stem, options dict)."""
    stem, opts, cur = [], {}, None
    for l in block_lines:
        m = opt_re.match(l)
        if m:
            cur = m.group(1); opts[cur] = [m.group(2)]
        elif cur: 
            if l: opts[cur].append(l)
        else:
            stem.append(l)
    return join(stem), {k: join(v) for k, v in opts.items()}

def parse_purcell(lines):
    k = next(i for i, l in enumerate(lines) if l.startswith("Answer Key & Rationales"))
    qpart, apart = lines[:k], lines[k:]
    cut = next((i for i, l in enumerate(apart) if l.startswith("How did you go")), len(apart))
    apart = apart[:cut]
    qs = {}
    hdr = re.compile(r"^Question (\d)\.(\d+) · (Multiple choice|Multiple response) · select (ONE|TWO|THREE)")
    idx = [(i, hdr.match(l)) for i, l in enumerate(qpart) if hdr.match(l)]
    for n, (i, m) in enumerate(idx):
        end = idx[n+1][0] if n+1 < len(idx) else len(qpart)
        block = [l for l in qpart[i+1:end] if not re.match(r"^Domain \d:", l)]
        stem, opts = parse_options(block, re.compile(r"^([A-F])\.\s*(.*)$"))
        qs[f"{m.group(1)}.{m.group(2)}"] = dict(
            domain=DOMAINS[int(m.group(1))-1], multi=m.group(3) == "Multiple response",
            pick=m.group(4), question=stem, options=opts)
    ans = re.compile(r"^(\d)\.(\d+) — Correct: ([A-F](?:, [A-F])*)")
    ai = [(i, ans.match(l)) for i, l in enumerate(apart) if ans.match(l)]
    out = []
    for n, (i, m) in enumerate(ai):
        end = ai[n+1][0] if n+1 < len(ai) else len(apart)
        body = [l for l in apart[i+1:end] if not re.match(r"^(Domain \d:|How did you go|If this helped|For more, follow)", l)]
        rat, why = split_explanation(body)
        key = f"{m.group(1)}.{m.group(2)}"
        q = qs[key]
        correct = [c.strip() for c in m.group(3).split(",")]
        note = None
        if not q["multi"] and len(correct) > 1:   # source PDF inconsistency (Q5.9)
            note = (f"The source PDF's answer key lists \"{m.group(3)}\" but this is a select-ONE question and the "
                    f"rationale describes option C. C is used here; please double-check against the source.")
            correct = ["C"]
        out.append(dict(source="Purcell", sourceLabel=FILES["Purcell"][1], ref=f"Q{key}",
                        domain=q["domain"], type="multi" if q["multi"] else "single", pick=q["pick"],
                        question=q["question"], options=q["options"], correct=correct,
                        explanation=rat, whyNot=why, sourceNote=note))
    return out

def parse_ab(lines, src):
    k = next(i for i, l in enumerate(lines) if re.match(r"^Q1\. Correct answer", l))
    qend = next(i for i, l in enumerate(lines) if l.startswith("Answer Key — Practice Set"))
    qpart, apart = lines[:qend], lines[k:]
    start = next(i for i, l in enumerate(qpart) if re.match(r"^1\. ", l))
    qpart = qpart[start:]
    qh = re.compile(r"^(\d+)\. (.*)$")
    idx = [(i, qh.match(l)) for i, l in enumerate(qpart) if qh.match(l) and int(qh.match(l).group(1)) == 1 + sum(1 for j,_ in [])] 
    # simple sequential scan: header = next expected number
    idx, exp = [], 1
    for i, l in enumerate(qpart):
        m = qh.match(l)
        if m and int(m.group(1)) == exp and exp <= 53:
            idx.append((i, m)); exp += 1
    qs = {}
    for n, (i, m) in enumerate(idx):
        end = idx[n+1][0] if n+1 < len(idx) else len(qpart)
        block = [m.group(2)] + qpart[i+1:end]
        stem, opts = parse_options(block, re.compile(r"^([A-D])\)\s*(.*)$"))
        qs[int(m.group(1))] = (stem, opts)
    ah = re.compile(r"^Q(\d+)\. Correct answer: ([A-D]) \[(.+)\]")
    ai = [(i, ah.match(l)) for i, l in enumerate(apart) if ah.match(l)]
    out = []
    for n, (i, m) in enumerate(ai):
        end = ai[n+1][0] if n+1 < len(ai) else len(apart)
        num = int(m.group(1)); stem, opts = qs[num]
        out.append(dict(source=src, sourceLabel=FILES[src][1], ref=f"Q{num}", domain=m.group(3),
                        type="single", pick="ONE", question=stem, options=opts, correct=[m.group(2)],
                        explanation=join(apart[i+1:end]), whyNot=None, sourceNote=None))
    return out

def main():
    allq = parse_purcell(text_of(FILES["Purcell"][0]))
    allq += parse_ab(text_of(FILES["A"][0]), "A")
    allq += parse_ab(text_of(FILES["B"][0]), "B")
    order = {d: i for i, d in enumerate(DOMAINS)}
    for q in allq:
        assert q["domain"] in order, q["domain"]
        assert set(q["correct"]) <= set(q["options"]), q["ref"]
        assert len(q["options"]) >= 4 and q["question"] and q["explanation"], q["ref"]
        q["goDeeper"] = None   # reserved for supplementary (non-source) explanations
    allq.sort(key=lambda q: (order[q["domain"]], q["source"] != "Purcell", q["source"], int(re.sub(r"\D", "", q["ref"].split(".")[-1]))))
    for n, q in enumerate(allq, 1): q["id"] = n
    d = ROOT / "data"; d.mkdir(exist_ok=True)
    (d / "questions.json").write_text(json.dumps(allq, indent=2, ensure_ascii=False), encoding="utf-8")
    (d / "questions.js").write_text("window.QUESTIONS = " + json.dumps(allq, ensure_ascii=False) + ";\n", encoding="utf-8")
    from collections import Counter
    c = Counter(q["domain"] for q in allq)
    print(len(allq), "questions"); [print(f"  {d}: {c[d]}") for d in DOMAINS]

if __name__ == "__main__":
    main()
