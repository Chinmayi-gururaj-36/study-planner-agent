"""Smart Study Planner Agent - a utility-based, learning, replanning agent.

PEAS
  Performance : deadlines met, workload balanced, high-utility tasks first
  Environment : student's tasks, deadlines, daily free hours (dynamic)
  Actuators   : produces/updates a day-by-day study schedule, warnings
  Sensors     : task list, hours logged, daily availability

Agent loop: perceive -> evaluate utility -> decide (allocate hours) -> act
(output plan) -> learn (adjust speed factor from logged progress) -> replan.
"""
import json
from dataclasses import dataclass, asdict, field
from datetime import date, timedelta
from pathlib import Path

MAX_SESSION = 2.0   # max hours on one task per day (spaced practice)
W_IMPORTANCE, W_DIFFICULTY, W_URGENCY = 0.4, 0.2, 0.4


@dataclass
class Task:
    name: str
    deadline: str            # ISO date
    hours_needed: float
    importance: int = 3      # 1-5
    difficulty: int = 3      # 1-5
    hours_done: float = 0.0

    @property
    def remaining(self):
        return max(self.hours_needed - self.hours_done, 0.0)


@dataclass
class AgentState:
    tasks: list = field(default_factory=list)
    daily_hours: float = 4.0
    speed_factor: float = 1.0   # >1 means student is slower than estimated


class StudyAgent:
    def __init__(self, state_file="state.json"):
        self.path = Path(state_file)
        self.state = self._load()

    # ---------- memory ----------
    def _load(self):
        if self.path.exists():
            d = json.loads(self.path.read_text())
            return AgentState([Task(**t) for t in d["tasks"]],
                              d["daily_hours"], d["speed_factor"])
        return AgentState()

    def save(self):
        d = {"tasks": [asdict(t) for t in self.state.tasks],
             "daily_hours": self.state.daily_hours,
             "speed_factor": self.state.speed_factor}
        self.path.write_text(json.dumps(d, indent=2))

    # ---------- perception ----------
    def add_task(self, task: Task):
        self.state.tasks.append(task)
        self.save()

    def set_availability(self, hours):
        self.state.daily_hours = hours
        self.save()

    # ---------- reasoning ----------
    def utility(self, t: Task, today: date) -> float:
        days_left = max((date.fromisoformat(t.deadline) - today).days + 1, 1)
        need = t.remaining * self.state.speed_factor
        urgency = min(need / days_left / self.state.daily_hours * 5, 5)
        return (W_IMPORTANCE * t.importance + W_DIFFICULTY * t.difficulty
                + W_URGENCY * urgency)

    def feasibility(self, today: date):
        """Check if total effort fits before each deadline (EDF test)."""
        warnings, cum = [], 0.0
        for t in sorted(self._active(), key=lambda x: x.deadline):
            cum += t.remaining * self.state.speed_factor
            days = max((date.fromisoformat(t.deadline) - today).days + 1, 1)
            if cum > days * self.state.daily_hours:
                warnings.append(
                    f"'{t.name}' is at risk: {cum:.1f}h of work due within "
                    f"{days} day(s) but only {days*self.state.daily_hours:.1f}h free.")
        return warnings

    def _active(self):
        return [t for t in self.state.tasks if t.remaining > 0]

    # ---------- decision + action ----------
    def plan(self, today: date = None, horizon=14):
        today = today or date.today()
        left = {t.name: t.remaining * self.state.speed_factor for t in self._active()}
        schedule = {}
        for i in range(horizon):
            day = today + timedelta(days=i)
            free, slots = self.state.daily_hours, {}
            # re-score every day: urgency changes as deadlines approach
            cand = [t for t in self._active()
                    if left[t.name] > 0 and date.fromisoformat(t.deadline) >= day]

            def critical(t):  # cannot afford to skip today and still finish
                dl = (date.fromisoformat(t.deadline) - day).days
                return left[t.name] > dl * MAX_SESSION
            ranked = sorted(cand, key=lambda t: (not critical(t), -self.utility(t, day)))
            for t in ranked:
                if free <= 0:
                    break
                h = round(min(MAX_SESSION, left[t.name], free), 2)
                if h > 0:
                    slots[t.name] = h
                    left[t.name] -= h
                    free -= h
            if slots:
                schedule[day.isoformat()] = slots
        warns = self.feasibility(today)
        for t in self._active():
            if left[t.name] > 0.01:
                warns.append(f"'{t.name}': {left[t.name]:.1f}h cannot be scheduled "
                             f"before its deadline / within the horizon.")
        return schedule, warns

    # ---------- learning ----------
    def log_progress(self, name, hours_spent, est_hours_covered):
        """hours_spent: real time studied. est_hours_covered: how much of the
        ORIGINAL estimate that time accomplished. ratio>1 => student is slower."""
        for t in self.state.tasks:
            if t.name == name:
                t.hours_done += est_hours_covered
        if est_hours_covered > 0:
            ratio = hours_spent / est_hours_covered
            self.state.speed_factor = round(
                0.7 * self.state.speed_factor + 0.3 * ratio, 3)  # moving average
        self.save()
