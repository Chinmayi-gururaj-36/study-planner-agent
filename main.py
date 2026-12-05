"""CLI for the Smart Study Planner Agent.
Usage:
  python main.py demo
  python main.py add "ML Assignment" 2026-12-12 8 --importance 5 --difficulty 4
  python main.py hours 5
  python main.py plan
  python main.py log "ML Assignment" 2 --covered 1   # spent 2h, covered 1h of estimate
"""
import argparse
from datetime import date
from agent import StudyAgent, Task


def show(agent, today=None):
    sched, warns = agent.plan(today)
    print(f"\n=== STUDY PLAN (speed factor {agent.state.speed_factor}, "
          f"{agent.state.daily_hours}h/day) ===")
    for d, slots in sched.items():
        print(d, " | ".join(f"{n}: {h}h" for n, h in slots.items()))
    for w in warns:
        print("WARNING:", w)
    if not warns:
        print("All deadlines look feasible.")


def demo():
    a = StudyAgent("demo_state.json")
    a.state.tasks.clear(); a.state.speed_factor = 1.0; a.set_availability(4)
    today = date(2026, 12, 7)
    for t in [Task("AI Project Viva", "2026-12-09", 5, 5, 3),
              Task("ML Assignment", "2026-12-14", 8, 4, 4),
              Task("DBMS Revision", "2026-12-12", 6, 3, 2),
              Task("Statistics Quiz", "2026-12-10", 3, 2, 3)]:
        a.add_task(t)
    print("--- Step 1: initial plan ---"); show(a, today)
    print("\n--- Step 2: student spent 2h but only covered 1h of estimated work (slower) ---")
    a.log_progress("AI Project Viva", 2, 1)
    show(a, today)
    print("\n--- Step 3: availability drops to 2h/day -> agent replans ---")
    a.set_availability(2); show(a, today)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["demo", "add", "hours", "plan", "log"])
    p.add_argument("args", nargs="*")
    p.add_argument("--importance", type=int, default=3)
    p.add_argument("--difficulty", type=int, default=3)
    p.add_argument("--covered", type=float)
    o = p.parse_args()
    if o.cmd == "demo":
        demo()
    else:
        ag = StudyAgent()
        if o.cmd == "add":
            ag.add_task(Task(o.args[0], o.args[1], float(o.args[2]),
                             o.importance, o.difficulty)); print("Task added.")
        elif o.cmd == "hours":
            ag.set_availability(float(o.args[0])); print("Updated.")
        elif o.cmd == "log":
            ag.log_progress(o.args[0], float(o.args[1]), o.covered); print("Logged.")
        else:
            show(ag)
