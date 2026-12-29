# STARTPROMPT — token-burn audit

Read-only. Execute `audit.yaml` in this folder root. The check is generic
(`generic_scope`): assume nothing from earlier runs or other machines —
every finding comes from the live files and the installed versions on the
audited machine.

1. If needed, create exactly one task with:
   `python3 tools/new_neutral_task.py --task-name token-burn-audit`
   (Linux/macOS `python3`, Windows `python`; equivalent with PowerShell 7:
   `pwsh -NoProfile -File tools/New-NeutralTask.ps1 -TaskName 'token-burn-audit'`)
2. Measure first (read-only), then use the output as the report's baseline:
   `python3 tools/measure_codex_burn.py --days 30` (Codex) and
   `python3 tools/measure_claude_burn.py --days 30` (Claude Code)
   (Windows: `python`. If one of the two is not installed, its tool reports
   N/A and so does the report — for other tools, inventory and native
   signals apply, locations in `measurement.other_tools`). Start both
   measurements at the same time and allow up to five minutes per run; with
   very many logs measure a shorter period (`--days 7`) and say so in the
   report. If the Claude measurement shows `SHELL-FIRST`,
   `SHELL-INSTEAD-OF-TOOL` or `LEVEL`, take the recommendation from
   `known_countermeasures.shell_first` in `audit.yaml`. A `DAY-STEP`
   (same version, longer outputs and less search/edit on a later day) is
   a finding not tied to a version: no older version helps then. Read a
   `QUOTA STEP` from the
   Codex measurement (the same tokens cost more quota) against the known
   incidents (`shared_pool_and_model_launch_drain`). Answer `WAIT POLLS`,
   `LIMIT WITHOUT EFFECT`, `LIMIT LATE`, `LATE COMPACTION` and `LARGE
   HISTORY` with `wait_polling` or `late_compaction` from
   `known_countermeasures`. `HINT` lines and the `FOLLOW-UP LOOP` are not a
   finding on their own.
3. **Fresh same-day pre-research** (fixed part of every run, before the
   checklist; `standing_research` in `audit.yaml`): check
   `known_provider_incidents` for currency AND search freshly per provider
   from `tools_to_consider` for new consumption bugs, quota reports and
   removed guardrail keys (GitHub issues, changelogs, forums). Put the
   research date and search terms in the report; propose new finds as dated
   additions to the list.
4. Run the checklist in `audit.yaml`.
   For Kimi Code also check `kimi_step_limits`. Measurement flags alone
   do not warrant recommendations. Establish the cause of waits first.
   Evaluate `subagent_model_inheritance` for every tool. Report generic
   helpers, workflows and named roles separately.
5. **Self-check** (`evidence_and_self_check` in `audit.yaml`) before writing
   the report: no finding without evidence, no recommendation without an
   evidenced finding, no fix without an acceptance criterion, nothing from
   `known_non_causes`. Put the result into the report as
   `self_check_result`.
6. Write the report to that task's `evidence/` (and a short `docs/` summary
   if useful). Structure and style follow `report_style`/`report_required`
   in `audit.yaml`: layperson-friendly summary on top, then a short,
   understandable audit trail (what was checked, what came out), clear
   recommendations covering every field in `finding_details` in `audit.yaml`,
   full technical evidence below. End with a copy-ready fix prompt
   for the end user's own AI — every fix with evidence and an acceptance
   criterion — also as a separate file `evidence/fix-prompt.md` so it can be
   copied directly.
7. Update only your own provider handoff under the task
   (`.claude/` / `.grok/` / `.codex/` / `.kimi-code/`).

If the user decides against a suggestion after the report, remove it from the
recommendations and `fix-prompt.md` and note it as a deliberate choice.

No config edits. No billing changes. No secrets in output.
