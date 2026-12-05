# Smart Study Planner Agent (BTAM531 – CIA-3)

A utility-based, learning AI agent in pure Python (no external libraries, no API keys).
It perceives tasks/deadlines/availability, scores each task by utility, builds a daily
study schedule, warns when deadlines are infeasible, and **learns** the student's real
pace from logged progress to replan automatically.

## Run
```
python main.py demo                                   # full walkthrough (3 scenarios)
python main.py add "ML Assignment" 2026-12-14 8 --importance 5 --difficulty 4
python main.py hours 4                                # daily free hours
python main.py plan                                   # show schedule + warnings
python main.py log "ML Assignment" 2 --covered 1      # spent 2h, covered 1h of estimate
```

## Agent design
| Element | Implementation |
|---|---|
| Type | Utility-based agent with learning + replanning |
| Percepts | Tasks, deadlines, importance, difficulty, daily hours, progress logs |
| Actions | Daily schedule, risk warnings |
| Utility | 0.4·importance + 0.2·difficulty + 0.4·urgency (recomputed every day) |
| Rule | "Critical" tasks (can't be skipped today) are scheduled first |
| Learning | Moving average of hours_spent / estimated_hours_covered → speed factor |
| Safety check | Earliest-Deadline-First feasibility test + unscheduled-work warnings |

Files: `agent.py` (agent), `main.py` (CLI/demo), `state.json` (memory).
