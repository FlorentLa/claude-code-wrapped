# Claude Code Wrapped

Your year with Claude Code, drawn as a page of slides: how much you and your agents did, the work
you leaned on, when you work, the words you keep typing, which of seven roles you played, and a
card you can post.

Everything is computed on your machine from files Claude Code already stores there. No network
connection is opened.

This is an unofficial tool. It is not made by Anthropic and is not affiliated with, sponsored or
endorsed by Anthropic. Claude and Claude Code are trademarks of Anthropic.

## Install

```bash
claude plugin marketplace add <address of this repository>
claude plugin install wrapped@claude-code-wrapped
```

The address is the one `git clone` takes, or `owner/name` for a repository on GitHub. Then, in a
new Claude Code session, ask for your year with Claude Code or type `/wrapped:recap`.

The script also runs on its own, with Python 3.8 or newer and no package to install:

```bash
python3 plugin/skills/recap/scripts/claude_wrapped.py --name Alex
```

| Option | Effect |
|---|---|
| `--name NAME` | First name shown on the cover and the card |
| `--year 2025` | Another year (default: this year) |
| `--out-dir DIR` | Where the files go (default: `~/claude-wrapped`) |
| `--counts-only` | A page to forward: none of your words, no skill, tool, agent or folder name |
| `--claude-home DIR` | Where Claude Code keeps its files (default: `CLAUDE_CONFIG_DIR`, else `~/.claude`) |

It writes three files and prints where they are, then your title.

| File | What it is |
|---|---|
| `claude-wrapped-<year>.html` | The slides, as one file that opens from disk and loads nothing |
| `claude-wrapped-<year>-card.svg` | The card, 1200 x 630; the page saves it as a PNG |
| `claude-wrapped-<year>.json` | The numbers every slide is drawn from |

On the card slide, "Save the video" makes `claude-code-wrapped-<year>.mp4` in your downloads: ten
slides in 40 seconds, 1080 x 1920, the shape of a phone screen, ready to post or to send to your
phone. Your browser makes it from the page in a few seconds; it has no sound.

## The seven titles

| Title | Earned by |
|---|---|
| The Orchestrator | Agents launched, workflows, schedules, jobs watched, messages between agents |
| The Builder | Edits to files, git, build and test commands |
| The Inventor | New files, renders |
| The Architect | Plans, merge requests, memory notes |
| The Experimenter | Scripts, commands on remote machines, steps in a browser, pipeline checks |
| The Investigator | Files read, searches in code, looks at files and logs, web pages |
| The Writer | Notes, documents, issues, chat, files shown to you |

Each call carries a weight that says how much it sets in motion: 1 for a look, 2 for a run or a
step outside the project, 3 for a change on disk, 5 for a recorded decision or for keeping agents
in step, 10 for work handed to another agent. The heaviest group gives the title; unweighted,
looking at files would decide every title.

## How it counts

Two sources, each used for what it holds completely.

- **What you typed** comes from the history of the prompt box (`history.jsonl`): prompts, sessions,
  days, hours in conversation, your week, your words. It covers the whole year. A slash command or
  a shell line typed at the prompt is not a prompt.
- **What Claude did** comes from the transcripts (`projects/**/*.jsonl`): tool calls, tokens, hours
  worked, agents, what was shipped, and the title. Claude Code deletes old transcripts, so these
  numbers are a minimum for the year; the Method slide says how many sessions still have one.

Rules that keep the numbers honest:

- A row copied into another transcript (a fork, a resumed session) is counted once.
- A reply is written as several rows that repeat its token usage; tokens are counted once per reply.
- A commit, a merge request or an issue counts only when the call that made it did not fail.
- A recent session with prompts in the history and no transcript was driven by a script or an
  agent, and is left out.
- Hours are sums of short gaps: a gap under 10 minutes between two of your prompts is conversation,
  a gap under 10 minutes between two steps of one agent is work by Claude. Waiting for a prompt is
  not work.

Tool results, request records and attachments are four fifths of the bytes on disk and are never
parsed, and the transcripts are read in parallel: tens of gigabytes take well under a minute on a
laptop.

## Privacy

- No session title, file path, command argument or message text is written to any output.
- A shell command is named on a slide only when it is on a list of well-known programs; anything
  else is shown as "own scripts" or "other".
- Some slides quote you: frequent words, sayings and one word per month, taken from typed prompts
  once pasted text, code, links and paths are removed, and only when at least four prompts contain
  them. Other slides name your skills, your tools, your agents and your project folders. The card
  and the video have none of this, and `--counts-only` removes it from the page.
- The video is made inside the page, by the browser's own encoder. The page cannot open a network
  connection, so the video goes nowhere but your downloads.
- The logo and the mascot are Anthropic's. They are read from the Claude Code extension of your
  editor when it is installed and are not part of this repository; without it the card and the
  page carry no picture.
- The colours are Claude Code's: its orange, the deeper orange of its buttons, its ivory and the
  dark of its mascot's eye.

## Known limits

- The prompt history starts when Claude Code started keeping it on this machine; activity before
  that shows in the transcripts only.
- A year with a prompt history and no transcript left has no title and no card.
- Claude Code's own statistics cache is not used: it attributes work to other days than the
  transcripts do and repeats a reply's tokens for each of its rows.
- A session an agent drove through a real prompt box, and whose transcript was kept, counts as
  yours.
- The video needs a browser that encodes H.264: Chrome, Edge, Firefox and Safari do. It is
  checked in Chrome, in Firefox and in WebKit, the engine of Safari.
- An MCP tool is recognised by what its name says (an issue, a pipeline, a merge request, a
  browser); a tool whose name says none of these is counted as a tool call and nothing more.

## Layout

| Path | Holds |
|---|---|
| `plugin/` | The Claude Code plugin: one skill, `recap` |
| `plugin/skills/recap/scripts/claude_wrapped.py` | The command |
| `plugin/skills/recap/scripts/wrapped/` | Counting: `reader`, `scan`, `collect`, `history`, `shapes`, `words`, `memory`, `summarise`, `story`, and the tables in `tables` and `classify`; `brand` finds Claude Code's own pictures |
| `plugin/skills/recap/scripts/wrapped/page/` | The slides and the card, drawn from the summary |
| `tests/` | `python3 -m unittest discover -s tests`; CI runs them on Python 3.8 and 3.12 |
| `scripts/` | `print_summary.py` prints the numbers; `preview_page.py` draws the page from a summary file; `check_page_in_chrome.py` drives a page in Chrome (keys, wheel, swipe, Play, the card as a PNG, the video as an MP4) and `save_video.py` saves the video from Chrome, Firefox or WebKit, both with `uv run --with playwright` |
| `spikes/transcript-scan/` | What the transcripts hold and what a full pass costs |
| `spikes/video-export/` | How a page becomes an MP4 inside the browser, with no library |
