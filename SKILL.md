---
name: wechat-relationship-analysis
description: Export local Windows WeChat chats to TXT and JSON, then build an explainable relationship analysis from private and attributable group interactions.
---

# WeChat export and relationship analysis

Use this skill only after the user identifies the WeChat account and authorizes the scope. Keep raw records, identifiers, avatars and detailed evidence on the local machine.

## Workflow

1. Check the Windows WeChat version and local account. If several accounts are present, ask the user to select one.
2. List chats by exact name or stable conversation ID. Resolve duplicate names before reading message text.
3. Export the selected conversations as TXT and JSON with speaker, timestamp, body, quote, media type and conversation ID. Use `--all-history` for a baseline and a bounded `--start/--end` interval for later runs.
4. Validate each export with its verification report. Preserve failed sessions and missing media as explicit gaps.
5. For relationship analysis, review private messages and attributable group exchanges in batches. Exclude announcements, broadcasts and messages addressed to other people. Do not create profiles for non-contact group members.
6. Score each contact with the eight dimensions in `references/scoring.md`. The model assigns integer dimension scores and a short evidence-based comment. Code only validates bounds, sums scores and keeps history.
7. For later runs, process only messages after the last successful checkpoint. Deduplicate with stable message IDs. Reprocess a narrow affected interval when a historical correction is found.
8. Run the public-release audit before publishing any code or examples.

## Privacy boundary

Never commit chat text, names, phone numbers, WeChat IDs, avatar files, account paths, keys, tokens, database snapshots, exports, or real screenshots. Use the synthetic fixtures under `examples/synthetic` for tests and documentation.

Read [references/export.md](references/export.md) for export operations, [references/scoring.md](references/scoring.md) for the rubric, [references/incremental.md](references/incremental.md) for checkpoints, and [references/publication.md](references/publication.md) before a public release.
