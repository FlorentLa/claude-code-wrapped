---
name: recap
description: Draw the user's Claude Code Wrapped, their year in review with Claude Code as a page of slides (sessions, prompts, hours, tokens, tool calls, agents, commits), the role they played (such as The Orchestrator), a card they can post and a 40-second phone video, computed on their machine. Use when the user asks for their year with Claude Code, their Claude Code Wrapped, a year in review, a recap or statistics of their Claude Code usage, how much they used Claude Code this year, their title, their card or their video.
---

# Claude Code Wrapped

One local command counts the user's year with Claude Code and draws it.

```bash
python3 "<this skill's base directory>/scripts/claude_wrapped.py"
```

| Add | When |
|---|---|
| `--name NAME` | The conversation already gave the user's first name |
| `--counts-only` | They want a page to forward: none of their words, no skill, tool, agent or folder name |
| `--year YEAR` | They ask about another year |
| `--out-dir DIR` | They want the files somewhere other than `~/claude-wrapped` |

Before running it, say in a sentence that the command reads the files Claude Code keeps here and
puts three files into `claude-wrapped` in the home folder, and that a large history takes about
half a minute.

## After it ran

It prints four lines: `Page:`, `Card:`, `Numbers:` and `Title:`.

- Tell them the title.
- Open the page: with this session's tool for showing a file if it has one, otherwise `open` on
  macOS or `xdg-open` on Linux.
- Say that the arrow keys or Play move through the slides and that the card slide has two
  buttons: "Save the card" writes the card as a PNG, and "Save the video" writes a 40-second
  video shaped for a phone screen into their downloads. Give the path of the card.
- `Numbers:` is the file every figure on the slides comes from. Mention it when they question one.

## Facts for their questions

| Question | Fact |
|---|---|
| Is this from Anthropic? | No. It is an unofficial tool, not affiliated with Anthropic; the closing slide and the card say so. |
| Does anything leave my machine? | No. The command opens no network connection and the page loads nothing. |
| What does it read? | The history of the prompt box and the session transcripts in Claude Code's folder. |
| Can I forward it? | The card holds the title and four counts, and the video holds counts and the title. The page also shows words they type often and the names of their skills, tools, agents and project folders; `--counts-only` draws it without those. |
| Where does the video go? | Into the browser's downloads. The browser makes it from the page; it is not uploaded. |
| Why are Claude's numbers a minimum? | Claude Code deletes old transcripts. The Method slide says how many sessions still have one. |

## If the command fails

Pass its message on unchanged and do not modify the script. "Nothing to show" means that year has
no prompt and no transcript on this machine. "is not Claude Code's folder" means `--claude-home`
names a folder that is not Claude Code's.
