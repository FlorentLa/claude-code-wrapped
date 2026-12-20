"""What a tool call counts as, and which title a year of actions earns."""

# Programs that may be named on a slide, by the action a call to them counts as. A command that
# starts with anything else is shown as "own scripts" or "other", so that the name or the path of
# a private script never reaches the page.
COMMANDS = {
    "build": """bazel black bun bundle cargo cmake deno dotnet eslint gh git glab go gradle gradlew java
                javac jest make mvn mypy npm npx pip pnpm poetry prettier pytest ruff rustc swift tox tsc
                uv vitest xcodebuild yarn""",
    "remote": """aws cdk colima docker eksctl finch helm kinit kubectl nvidia-smi podman rsync sam sbatch
                 scp squeue srun ssh terraform""",
    "script": "bash jupyter node osascript perl python Rscript ruby sh zsh",
    "render": "agg asciinema blender convert ffmpeg ffprobe inkscape magick pandoc rsvg-convert sips",
    "peek": """awk cat curl cut df diff du file find free grep head jq less ls lsof md5sum open pgrep ps rg
               sed sha256sum shasum sort stat tail top tree uniq wc wget which xxd zcat""",
}
OWN_SCRIPTS = "own scripts"
COMMAND_ACTION = {name: action for action, names in COMMANDS.items() for name in names.split()}
COMMAND_ACTION[OWN_SCRIPTS] = "script"
# Known programs that are neither counted as an action nor listed among the commands run most.
PLUMBING = frozenset("""cd chmod cp date echo env export false kill ln mkdir mv printf pwd read rm set sleep
source tar tee test touch true unset unzip wait xargs zip""".split())

# action -> how a slide names it
ACTIONS = {
    "read": "Files read",
    "find": "Searches in code",
    "peek": "Looks at files and logs",
    "lookup": "Web searches and pages read",
    "edit": "Edits to files",
    "create": "Files created",
    "build": "Git, build and test commands",
    "script": "Scripts launched",
    "remote": "Commands on remote machines",
    "render": "Pictures and films rendered",
    "browse": "Steps in a browser",
    "pipeline": "CI pipeline actions",
    "note": "Notes saved",
    "plan": "Plans proposed",
    "memory": "Memory notes written",
    "review": "Merge request actions",
    "issue": "Tracker actions",
    "doc": "Documents read and edited",
    "chat": "Chat and mail actions",
    "show": "Artefacts shown",
    "agent": "Agents launched",
    "workflow": "Workflows run",
    "schedule": "Schedules set",
    "watch": "Jobs watched",
    "relay": "Messages between agents",
    "skill": "Skills called",
}

# title key -> (title, one line, {action: weight}). A weight says how much one call sets in motion: 1 for
# a look, 2 for a run or a step outside the project, 3 for a change on disk, 5 for a recorded
# decision or for keeping agents in step, 10 for work handed to another agent. Unweighted, looking
# at files would decide every title.
TITLES = {
    "orchestrator": ("The Orchestrator",
                     "You keep many hands moving at once: agents launched, scheduled and kept in step with each other.",
                     {"agent": 10, "workflow": 10, "schedule": 10, "watch": 5, "relay": 5}),
    "builder": ("The Builder",
                "You change what is there until it holds: edits, builds and tests, one commit after another.",
                {"edit": 3, "build": 2}),
    "inventor": ("The Inventor",
                 "You start from an empty page: new files and new pictures that did not exist this morning.",
                 {"create": 3, "render": 2}),
    "architect": ("The Architect",
                  "You decide before you build: plans, reviews and the notes Claude keeps for next time.",
                  {"plan": 5, "review": 5, "memory": 5}),
    "experimenter": ("The Experimenter",
                     "You run it to see what really happens: scripts, remote machines, browsers and pipelines.",
                     {"script": 2, "remote": 2, "browse": 2, "pipeline": 2}),
    "investigator": ("The Investigator",
                     "You look at everything before you touch it: files read, code searched, pages looked up.",
                     {"read": 1, "find": 1, "peek": 1, "lookup": 2}),
    "writer": ("The Writer",
               "You put the work into words others can act on: notes, documents, issues and messages.",
               {"note": 3, "doc": 2, "issue": 2, "chat": 2, "show": 5}),
}

# The day in quarters, from 06:00.
QUARTERS = ("Mornings", "Afternoons", "Evenings", "Nights")
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()

# Two prompts of a person, or two steps of an agent, closer together than this belong to one
# stretch: time in conversation for the person, time worked for the agent.
GAP_MIN = 10


def quarter_of(hour):
    return (hour - 6) // 6 % 4
