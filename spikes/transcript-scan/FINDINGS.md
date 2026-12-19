# Transcript scan

What a pass over every Claude Code transcript on one busy machine costs, and what the rows hold.
Measured on Claude Code 2.1.x transcripts: tens of gigabytes in a few thousand files.

## What works

- **Skip tool results unparsed.** A line that holds `"type":"tool_result"` as JSON structure is a tool
  result (inside a string the quotes are escaped, so text never matches). Those lines are a little over half of
  the bytes. Lines that start with `{"type":"api-request`, `{"type":"file-history` or `{"type":"attachment`
  are another quarter. A fifth is left to parse.
- **Read in parallel.** Eight processes, one file per task, largest first: about half a minute for
  everything (`timing.py ~/.claude 8`). One process that parses every line needs minutes.
- **Deduplicate.** There are twice as many assistant rows as assistant messages: Claude Code writes one row
  per content block and repeats `message.id` and `usage` on each, so tokens are counted once per message
  id. A few hundred rows repeat across a dozen files (forks and resumed sessions), so rows are deduplicated by `uuid`
  across files.

## What the rows hold

- Conversation rows start with `{"parentUuid"`; every other kind starts with `{"type":"<kind>"`.
- `user` rows: `isSidechain`, `agentId`, `isMeta`, `isCompactSummary`, `toolUseResult`, and on recent
  builds `promptSource` (`typed`, `queued`, `system`, `sdk`) and `turnOrigin` (`human`,
  `task_notification`, `sdk`).
- `assistant` rows: `message.model`, `message.usage` (`input_tokens`, `output_tokens`,
  `cache_read_input_tokens`, `cache_creation_input_tokens`), `tool_use` blocks, `agentId` in a
  subagent's file.
- `system` rows by `subtype`: `turn_duration` (`durationMs`), `compact_boundary`, `api_error`,
  `model_fallback`, `away_summary`.
- `cost-state` rows hold a session's totals and are written when its process ends, so a session that is
  still alive or was killed has none.
- `pr-link` rows repeat on every turn of a session that has a merge request; count distinct `prUrl`.

## What does not work

- **Transcripts as the record of what a person typed.** About 3% of the `user` rows that are not
  tool results carry `promptSource: typed` or `queued`, and 98% of those have an entry in
  `history.jsonl` within 90 s. Of the older rows with no such field, 3% do: the rest are messages
  between agents, scheduled prompts and task notifications. `history.jsonl` is the record of the
  prompt box: `display`, `timestamp` (ms), `project`, `sessionId`.
- **Transcripts as the record of the year.** Of the sessions with entries in the history, only a
  minority still has a transcript. Transcripts are deleted after a while, so what they count is
  a floor.
- **The history as typed by the person only.** A session an agent drives through a pseudo-terminal
  writes to the same history, and its transcript is removed when the run ends. A recent session
  with no transcript is such a run.
- **`stats-cache.json` as a complement.** Its daily tool calls do not line up with the transcripts
  (many times as many on one day, about the same on another), and its tokens are about
  1.8 times the per-reply count on days where the tool calls agree, the ratio of rows to replies.
  Mixing it in would add numbers counted by another rule.
- **`turn_duration` as the longest turn.** The longest runs for days: a turn stays open while an
  agent waits on a schedule.
- **Row kind from the head of a line.** `assistant` and `attachment` rows carry `type` after the
  message, thousands of bytes in. An attachment is recognised by `,"attachment":{` in its first
  120 bytes instead.

## Scripts

- `shape.py`: row types, keys and block types of a sample, with no content.
- `special.py`: values of the short scalar fields.
- `timing.py`: the timed full pass.
- `prompts.py`: where user rows come from, by the fields that say so.
- `shipped.py`: how the results of calls that ship something read.
