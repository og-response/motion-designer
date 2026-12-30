# Harness

The skill works with any agent that can run a shell, read files and see images.

| Step | Claude Code | Codex | Others |
|---|---|---|---|
| `SKILL_DIR` | written out in SKILL.md | the folder of the `SKILL.md` you opened | the same |
| plan and wait for a yes | `EnterPlanMode`, then `ExitPlanMode` with the brief | the brief in chat, then stop | the same |
| ask one thing | `AskUserQuestion` | a question in chat, then stop | the same |
| look at a PNG | `Read` | `view_image` | your own tool |
| run in the background | `Bash` with `run_in_background` | `nohup … > out/x.log 2>&1 &` | the same |
| use the browser | Claude in Chrome | your browser tool | ask the user to do it |
| send a file | `SendUserFile`, else the path | the path | the path |

Each shell call starts fresh, so write absolute paths. A render is done when the script prints its last line.
