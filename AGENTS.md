# ERRATA project instructions

Read [CODEX.md](CODEX.md) in this worktree before planning, editing, analysing results or reviewing this paper. Use its two research questions to keep the manuscript focused. If the file is missing, check the branch and report the discrepancy.

The paper traces published corrections to item inclusion and accepted answers, then isolates their effects on fixed predictions. Keep label adjudication, patch tooling and cross-family counts subordinate to that goal. Check the current worktree before using any other checkout's data. Keep the main text at exactly eight pages, with Limitations beginning on page nine. Follow the verification and release steps in CODEX.md for relevant changes.

Answer the author in Vietnamese unless asked otherwise. Write the manuscript and reproducibility documentation in English.

<!-- BEGIN P05 SHARED VAULT -->
## Shared vault and session handoff

This project uses the shared vault at `D:/Obisidiant vault` and project ID `P05-ERRATA`. The author has requested that every agent entering this repository load that context and save a handoff after substantive work. Keep what you hold in context small: read only what the steps below name.

At the start of each new work session, before planning or editing
1. Read `D:/Obisidiant vault/03-Projects/P05-ERRATA/current.md`. It is at most 3 KB and holds the live state. Open `overview.md` (scope), `agents-p05.md` (how agents hand work over) or files in `log/` only when `current.md` points you there or the task needs them. Do not read the whole of `log/`, `04-Tasks/` or `05-Sessions/`.
2. Read `D:/Obisidiant vault/AGENTS.md` and `00-System/START-HERE.md` only when you need to write to the vault or the task goes beyond this project.
3. Check the actual checkout path, branch, HEAD and dirty state. Read this checkout's `CODEX.md` when present. If it is absent, use the vault to locate the `plan-to-4` worktree and read its goal before working on the paper. Keep the author's requested destination and preserve existing changes. Record which checkout supplied each result.
4. Use a unique owner ID for this session. Before editing a vault file that already exists, follow `D:/Obisidiant vault/00-System/COORDINATION.md` and acquire the path through `Tools/Claim-Work.ps1` (PowerShell 7). Read the file again after acquiring the claim. Creating a new file of your own, such as this session's log file, needs no claim.

After completing, pausing or handing off substantive work, before the final answer
1. Follow `D:/Obisidiant vault/02-Workflows/common/handoff.md`.
2. Create or update this session's own log file at `D:/Obisidiant vault/03-Projects/P05-ERRATA/log/YYYY-MM-DD-HHMM-<agent>.md` (type `project-log`; see `06-Templates/session.md` for the fields). Reuse it for later checkpoints in the same session. Include the task, checkout, branch, HEAD, initial and final dirty state, changed files, checks actually run with exit status, evidence paths, unresolved issues and the next step. Do not write new handoffs to `05-Sessions/`; that folder keeps only older notes and work outside any project.
3. Rewrite `03-Projects/P05-ERRATA/current.md` only when the project state changes. Claim it, read it again, then replace it as a whole and keep it at 3 KB or less. Move anything that is history, not state, into the log file. Update a task in `04-Tasks/` only if you worked on an existing one.
4. Append one line `- HH:MM · P05-ERRATA: <what you did>` to the end of `D:/Obisidiant vault/11-Daily/YYYY-MM-DD.md` (create the file from `06-Templates/daily.md` if it is missing). Append only; no claim is needed.
5. Release claims after all writers have stopped. If a job is still running, record its owner, PID/job ID, output and claims retained in the log file. Report a failed handoff explicitly. Do not claim that a note was saved until the write succeeded.

The vault holds shared guidance and provenance. Paper goals remain in the paper worktree's `CODEX.md`. Keep raw research data in their owning storage. Respect the current platform's permissions. If the vault is inaccessible, state that limitation, continue independent authorized work and keep a local handoff for later transfer. An interrupted process can stop before saving, so preserve checkpoints when useful.
<!-- END P05 SHARED VAULT -->
