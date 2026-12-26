"""Freeze the PLAN-TO-4 submission and prepare a reproducible, line-number-free review copy."""
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
WORKTREE = Path(r"C:\Users\Crink\openresearch\worktrees\1c29bea9-5259-48a5-9df1-2f87247fa63a\chat_09ee4fb8-94aa-4779-b10a-4d87b7328041")
PREV = Path(r"D:\PROJECT\NCKH\ACL27-P05-ERRATA-ce761f\deliverables\mock-review-2026-12-14")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if (HERE / "manifest.json").exists():
        raise SystemExit("Already prepared; refusing to replace the frozen version")
    if not (HERE / "paper-clean.pdf").exists():
        shutil.copy2(WORKTREE / "manuscript/main.pdf", HERE / "submitted.pdf")
        shutil.copy2(PREV / "workflow-original.md", HERE / "workflow-original.md")
        ignored = shutil.ignore_patterns(
            "*.aux", "*.bbl", "*.blg", "*.log", "*.fls", "*.fdb_latexmk", "*.out", "*.synctex.gz", "__pycache__", "main.pdf"
        )
        source = HERE / "source/manuscript"
        if not source.exists():
            shutil.copytree(WORKTREE / "manuscript", source, ignore=ignored)
        build = HERE / "build"
        if not build.exists():
            shutil.copytree(source, build)
        tex = (build / "main.tex").read_text(encoding="utf-8")
        if r"\usepackage[review]{acl}" in tex:
            (build / "main.tex").write_text(
                tex.replace(r"\usepackage[review]{acl}", r"\usepackage[final]{acl}"), encoding="utf-8"
            )
        run = subprocess.run(
            ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
            cwd=build,
            capture_output=True,
        )
        (HERE / "clean-build.log").write_bytes(run.stdout + run.stderr)
        if run.returncode:
            raise SystemExit("Clean build failed; see clean-build.log")
        shutil.copy2(build / "main.pdf", HERE / "paper-clean.pdf")
    source = HERE / "source/manuscript"
    source_hashes = {
        str(p.relative_to(source)).replace("\\", "/"): digest(p)
        for p in sorted(source.rglob("*"))
        if p.is_file()
    }
    clean, submitted = PdfReader(HERE / "paper-clean.pdf"), PdfReader(HERE / "submitted.pdf")
    pdftotext = shutil.which("pdftotext")
    chunks, page_map = [], []
    headings_to_track = [
        "Discussion and Conclusion",
        "Limitations",
        "Ethics Statement",
        "References",
        "The Copy Census",
        "Further Details",
        "Lineage Matching and Evaluation",
        "LLM Adjudication of the Corrections",
        "Assets, Terms and AI Assistance",
    ]
    for n in range(1, len(clean.pages) + 1):
        page = (
            subprocess.check_output(
                [pdftotext, "-f", str(n), "-l", str(n), "-enc", "UTF-8", str(HERE / "paper-clean.pdf"), "-"]
            )
            .decode("utf-8")
            .replace("\r", "")
            .replace("\f", "")
        )
        chunks.append(f"===== PDF page {n} of {len(clean.pages)} =====\n{page}\n")
        found = [h for h in headings_to_track if h in page]
        if found:
            page_map.append({"page": n, "headings": found})
    text = "".join(chunks)
    (HERE / "paper.txt").write_text(text, encoding="utf-8", newline="\n")

    def first_page(prefix: str, min_page: int = 1) -> int:
        for entry in page_map:
            if entry["page"] >= min_page and any(h == prefix for h in entry["headings"]):
                return entry["page"]
        raise ValueError(f"Heading not found: {prefix}")

    p_disc = first_page("Discussion and Conclusion")
    p_lim = first_page("Limitations")
    p_eth = first_page("Ethics Statement")
    p_ref = first_page("References", min_page=8)
    p_a = first_page("The Copy Census", min_page=10)
    p_b = first_page("Further Details", min_page=10)
    p_c = first_page("Lineage Matching and Evaluation", min_page=10)
    p_d = first_page("LLM Adjudication of the Corrections", min_page=10)
    p_e = first_page("Assets, Terms and AI Assistance", min_page=10)
    n_pages = len(clean.pages)
    n_lines = len(text.splitlines())

    layout_sentence = (
        f"The body is pages 1 to 8, with Discussion and Conclusion on page {p_disc}. "
        f"Limitations and Ethics begin on page {p_lim}; References begins on page {p_ref} "
        f"and continues onto page {p_a}, where Appendix A begins; "
        f"Appendix B begins on page {p_b}, Appendix C on page {p_c}, Appendix D on page {p_d}, "
        f"and Appendix E occupies pages {p_e}-{n_pages}."
    )

    manifest = {
        "review_date": "2026-12-14",
        "round": "plan-to-4-verification",
        "timezone": "Asia/Saigon",
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=WORKTREE).decode().strip(),
        "git_status_at_freeze": subprocess.check_output(["git", "status", "--short"], cwd=WORKTREE).decode(),
        "submitted_sha256": digest(HERE / "submitted.pdf"),
        "clean_sha256": digest(HERE / "paper-clean.pdf"),
        "text_sha256": digest(HERE / "paper.txt"),
        "submitted_pages": len(submitted.pages),
        "clean_pages": n_pages,
        "text_lines": n_lines,
        "chunk": 450,
        "layout": layout_sentence,
        "source_change": r"Only in build copy: \usepackage[review]{acl} -> \usepackage[final]{acl}",
        "extraction": "pdftotext page by page, default column order, UTF-8; not markitdown",
        "source_sha256": source_hashes,
        "page_map": page_map,
    }
    (HERE / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    profiles = json.loads((PREV / "profiles.json").read_text(encoding="utf-8"))
    (HERE / "profiles.json").write_text(json.dumps(profiles, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    paper_txt_posix = str(HERE / "paper.txt").replace("\\", "/")
    common = f"""You are a reviewer on the ACL 2027 technical program committee, writing a round-one review of the submission "Errata Propagation: Auditing Benchmark Updates in Public Copies and Evaluation Harnesses". The review is double blind. This is a private simulated review for the author.

The full paper text is in {paper_txt_posix}. It was extracted page by page using pdftotext from a clean rebuild of the submitted PDF ({n_pages} pages), changing only the ACL package option from review to final to remove margin line numbers. {layout_sentence} The body limit is 8 pages. Page markers look like "===== PDF page N of {n_pages} =====". Tables appear as extracted text. Figures are NOT visible to you: you only see their captions and any text inside them. Do not praise or penalize figure quality; say so where it matters. Formula and table extraction may be imperfect: distinguish ambiguity from a proven paper error.

Read the whole file before writing. It is {n_lines} lines: call Read on {paper_txt_posix} with offset and limit in consecutive chunks of 450 lines until you reach the end. You may batch independent Read calls in parallel, avoiding output truncation. ACL reviewers are not required to read the appendix, but here read all of it to check claims in the body.

YOUR PROFILE
{{PROFILE}}

CALIBRATION
For this simulation, use a 20% main-conference acceptance-rate calibration assumption, not a known ACL 2027 statistic. Review as a careful, skeptical but fair PC member. Anchor every weakness to a section and PDF page. Do not invent content that is not in the paper. Do not soften scores to be polite. If something is unclear rather than wrong, say it is unclear. Negative findings and resource contributions are legitimate ACL contributions; do not demand a new model solely because this is an audit.

Judge against ACL criteria: novelty, significance and usefulness for NLP evaluation and benchmark maintenance; technical soundness of the audit, lineage matching and statistical reasoning; quality and realism of the evaluation (sampling frame, baselines, controls, ground truth and statistical rigor); practicality, coverage and operational cost; clarity of presentation; reproducibility and accessibility of released resources.

Use the custom rubric below, from the author's supplied mock-review workflow. It is NOT the official ARR overall-assessment scale, and 3 here does not mean ARR Findings.
Overall: 1 Reject (fatal problems or insufficient contribution); 2 Weak reject (valuable but major weaknesses; would not champion); 3 Weak accept (acceptable; would not oppose); 4 Accept (should accept; would champion in PC discussion); 5 Strong accept (outstanding).
Expertise: 1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert.
Auxiliary scales: 1 very weak, 2 weak/substantial gaps, 3 adequate/moderate novelty with limitations, 4 strong, 5 exceptional. Technical soundness 3 means main claims largely supported with remaining gaps; evaluation 3 means sufficient support for main claims, with limitations. P_ACCEPT is a subjective estimate of main-conference acceptance after discussion, not an empirical forecast and not main-plus-Findings acceptance.

OUTPUT
Return the review in exactly this format, in English, with no preamble and nothing after it:

OVERALL_MERIT: <1 to 5> (1 Reject, 2 Weak reject, 3 Weak accept, 4 Accept, 5 Strong accept)
REVIEWER_EXPERTISE: <1 to 4> (1 No familiarity, 2 Some familiarity, 3 Knowledgeable, 4 Expert)
NOVELTY: <1 to 5>
TECHNICAL_SOUNDNESS: <1 to 5>
EVALUATION: <1 to 5>
PRESENTATION: <1 to 5>
RELEVANCE_TO_ACL: <1 to 5>
P_ACCEPT: <your probability, 0 to 1, that this paper is accepted after PC discussion>

## Paper summary
3 to 5 sentences.

## Strengths
- S1 ...

## Weaknesses
- W1 [MAJOR or MINOR] (section, page N) ...

## Questions for the authors
At most 5, numbered. Only questions whose answers could change your score.

## What would raise your score
At most 3 bullets.

## Checkable issues
A Markdown table with columns: ID | Page | Quote from the paper (at most 20 words, verbatim) | Problem. List only concrete, verifiable problems: numbers that contradict each other, claims the cited table or section does not support, terms used before they are defined, numbers that do not add up. Write "none" if there are none.

Do not modify any file. Use ONLY the Read tool on {paper_txt_posix} (and your assigned brief if needed). Do not run shell commands, do not inspect source code, prior reviews, other files, project history, network resources or other reviewers' outputs. Do not spawn agents. Return the review as your final response; the coordinator will save it verbatim.
"""
    (HERE / "brief-common.txt").write_text(common, encoding="utf-8", newline="\n")
    for rid, prof in profiles.items():
        (HERE / f"brief-{rid}.txt").write_text(common.replace("{PROFILE}", prof), encoding="utf-8", newline="\n")

    print(json.dumps({k: v for k, v in manifest.items() if k not in {"source_sha256", "git_status_at_freeze"}}, indent=2))


if __name__ == "__main__":
    main()
