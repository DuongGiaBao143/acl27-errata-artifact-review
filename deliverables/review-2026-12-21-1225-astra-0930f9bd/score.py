"""Score complete independent simulated reviews without imputing missing reviews."""
import json
import re
from pathlib import Path
from statistics import mean

root = Path(__file__).resolve().parent
keys = ["OVERALL_MERIT", "REVIEWER_EXPERTISE", "NOVELTY", "TECHNICAL_SOUNDNESS", "EVALUATION", "PRESENTATION", "RELEVANCE_TO_ACL", "P_ACCEPT"]
records, panels = {}, {}
for code, name in [("a", "GPT-6.3 Astra xhigh"), ("s", "Sonnet 5.5 high")]:
    rows = []
    for index in range(1, 4):
        label = code + str(index)
        path = root / (label + ".md")
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf8")
        scores = {}
        for key in keys:
            value = float(re.search(r"(?m)^" + key + r":\s*([\d.]+)", text).group(1))
            if key == "P_ACCEPT":
                assert 0 <= value <= 1
            else:
                assert value.is_integer() and 1 <= value <= (4 if key == "REVIEWER_EXPERTISE" else 5)
            scores[key] = value
        for h in ("Paper summary", "Strengths", "Weaknesses", "Questions for the authors", "What would raise your score", "Checkable issues"):
            assert "## "+h in text, (label,h)
        rows.append(scores)
        records[label] = scores
    if rows:
        merits = [r["OVERALL_MERIT"] for r in rows]
        weights = [r["REVIEWER_EXPERTISE"] for r in rows]
        panels[name] = dict(n=len(rows), means={k:mean(r[k] for r in rows) for k in keys},
                            weighted=sum(m*w for m,w in zip(merits,weights))/sum(weights),
                            spread=max(merits)-min(merits), champions=sum(m>=4 for m in merits),
                            rejects=merits.count(1))
result = dict(records=records, panels=panels)
(root/"scores.json").write_text(json.dumps(result, indent=2), encoding="utf8")
print(panels)
