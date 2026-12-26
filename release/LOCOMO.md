# LoCoMo selection replay

Run from the extracted archive root. Python 3.12 and PyArrow suffice for the public replay. No credentials, model calls or new judgments are required. All scores refer to categories 1–4.

    python reproduce/verify_study.py
    python reproduce/locomo/replay.py --out locomo-output
    python reproduce/locomo/policies.py

The first command works offline. The locomo field uses study/locomo.csv, with one row per configuration, judge and conversation. For each configuration, sum counts over conversations before taking ratios. Subtract the original correct/n from (correct − drop_correct)/(n − drop_n) and multiply by 100. Weight configurations equally. Caura's two rows per conversation have identical answers. Use caura1 (GPT-4o) in the primary analysis and substitute caura0 (GPT-4o-mini) in the sensitivity check.

The second command retrieves 15 files at the revisions and SHA-256 values in reproduce/locomo/sources.json. It checks published percentages and matches every occurrence by conversation, question, category and stringified reference. It writes configurations.csv, conversations.csv and summary.json. To run from a local mirror pass --input DIR with each file named by its manifest key. The six columns in study/locomo.csv are the corresponding columns of conversations.csv. The scripts retain repeated rows. All repeated tuples are unflagged. Two Narva positions per configuration differ from original positions. Caura's GPT-4o category summary uses legacy counts, so the script uses its row-level correct_gpt-4o judgments.

The third command checks identical audit files, the 99 disputed IDs and the published EverOS score pairs. It also applies the mask to a separate Feather legacy log, outside the ten configurations. The [Feather filter](https://github.com/feather-store/feather/blob/1d2aee838f8bd78bffb9d440ba0c6e443a818ef1/bench/locomo.py#L1195-L1226) and [EverOS rejudging procedure](https://github.com/EverMind-AI/EverOS/blob/4a023623d8b4dc6c239b722b0010d5af05d433e7/benchmarks/run.py#L2641-L2654) implement different decisions. We recover integer counts from the published EverOS percentages at n=1,540. Paired item judgments and a repeated original-reference control are unavailable. Those pairs cannot isolate reference changes.

The 99 exclusions follow the community audit's labels, leaving its 57 citation-only flags in place. No upstream acceptance or independent validation of the proposed answers is assumed. The effect on the three archives is retrospective. The kit contains no conversation text, annotations or generated answers.
