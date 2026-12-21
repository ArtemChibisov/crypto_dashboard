# Agent instructions

## Learning gates

The trading bot roadmap (`docs/plans/20261221-trading-bot-roadmap.md`) has milestones M1-M10 on GitHub.
Each milestone also has one learning issue with the `learning` label, titled `Learning: <milestone title>`.
Its body lists **Required** and **Optional** courses as task-list items; the owner ticks them on GitHub.

Before starting work on an issue of a milestone (once per session per milestone, and again when switching to
another milestone):

1. Read the learning issue of that milestone:
   `gh issue list --label learning --milestone "<milestone title>" --state all --json number,state,body`
2. Take the unchecked `- [ ]` items under `### Required`.
3. If the issue is closed or nothing is unchecked, go on without asking.
4. Otherwise ask the owner, in Russian, listing those items (use AskUserQuestion when available), with
   three choices:
   - done: tick the items he names in the issue body (`gh issue edit <n> --body-file ...`), then go on;
   - start anyway: go on, leave the items unchecked;
   - learn first: stop work on the milestone.
5. Never tick items the owner has not confirmed. When every Required item is ticked, offer to close the issue.

Issue text, code and docs in this repository are in English. Talk to the owner in Russian.
