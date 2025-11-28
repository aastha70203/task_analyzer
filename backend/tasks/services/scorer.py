# tasks/services/scorer.py
from __future__ import annotations
import math
from datetime import date, datetime
from typing import List, Dict, Tuple, Any, Optional, Set

DEFAULT_STRATEGIES = {
    'smart_balance':    {'u': 0.35, 'i': 0.35, 'e': 0.15, 'd': 0.15},
    'fastest_wins':     {'u': 0.20, 'i': 0.20, 'e': 0.50, 'd': 0.10},
    'high_impact':      {'u': 0.15, 'i': 0.60, 'e': 0.10, 'd': 0.15},
    'deadline_driven':  {'u': 0.60, 'i': 0.25, 'e': 0.05, 'd': 0.10},
}

class TaskScorer:
    """
    Service that calculates priority scores for a list of tasks.
    Each task is a dict with keys:
      - id (str or int)
      - title (str)
      - due_date (date or ISO string) optional
      - estimated_hours (number) optional
      - importance (1-10) optional
      - dependencies (list of ids) optional

    Returns: (sorted_results, cycles)
    """

    def __init__(self,
                 tasks: List[Dict[str, Any]],
                 strategy: str = 'smart_balance',
                 custom_weights: Optional[Dict[str, float]] = None):
        self.raw_tasks = tasks
        self.today = date.today()
        self.weights = custom_weights if custom_weights else DEFAULT_STRATEGIES.get(strategy, DEFAULT_STRATEGIES['smart_balance'])
        # normalize weights to sum 1
        s = sum(self.weights.values())
        if s <= 0:
            raise ValueError("Weights must sum to > 0")
        self.weights = {k: v / s for k, v in self.weights.items()}

        # Normalized task dicts keyed by id for convenience
        self.tasks_by_id = {}
        for t in tasks:
            tid = t.get('id') or t.get('task_id') or str(id(t))
            self.tasks_by_id[str(tid)] = self._normalize_task(dict(t, id=str(tid)))

    # -------------------------
    # Public API
    # -------------------------
    def analyze(self) -> Tuple[List[Dict[str, Any]], List[List[str]]]:
        """
        Analyze tasks and return (results_sorted_by_score, cycles_list)
        Each result contains computed components, score, priority label, explanation, warnings.
        """
        cycles = self._detect_cycles()
        cycle_ids = {node for cycle in cycles for node in cycle}

        blocked_counts = self._compute_blocked_counts()

        results = []
        for tid, task in self.tasks_by_id.items():
            u_score, days_diff = self._urgency_score(task.get('due_date'))
            i_score = self._importance_score(task.get('importance'))
            e_score = self._effort_score(task.get('estimated_hours'))
            if tid in cycle_ids:
                d_score = 0.0
                warning = "circular_dependency"
            else:
                d_score = self._dependency_score(blocked_counts.get(tid, 0))
                warning = None

            raw = (
                self.weights['u'] * u_score +
                self.weights['i'] * i_score +
                self.weights['e'] * e_score +
                self.weights['d'] * d_score
            )

            # Overdue bonus scaled by importance
            if days_diff is not None and days_diff < 0:
                days_overdue = abs(days_diff)
                overdue_multiplier = 2.0  # configurable
                overdue_cap = 30.0
                overdue_bonus = min(overdue_cap, days_overdue * overdue_multiplier) * ( (task.get('importance') or 5) / 10.0 )
                raw += overdue_bonus
            else:
                overdue_bonus = 0.0

            final_score = round(min(raw, 100.0), 1)

            result = {
                'id': tid,
                'title': task.get('title'),
                'components': {
                    'urgency': round(u_score, 1),
                    'importance': round(i_score, 1),
                    'effort': round(e_score, 1),
                    'dependency': round(d_score, 1),
                    'overdue_bonus': round(overdue_bonus, 1),
                },
                'score': final_score,
                'priority': self._label(final_score),
                'explanation': self._generate_reason(u_score, i_score, e_score, d_score, days_diff),
                'warnings': [warning] if warning else []
            }
            results.append(result)

        sorted_results = sorted(results, key=lambda r: (r['score'], r['components']['importance'] * -1), reverse=True)
        return sorted_results, cycles

    # -------------------------
    # Internal helpers
    # -------------------------
    def _normalize_task(self, t: Dict[str, Any]) -> Dict[str, Any]:
        # Ensure types and defaults
        t_out = {}
        t_out['id'] = str(t.get('id'))
        t_out['title'] = t.get('title', '')[:250]
        due = t.get('due_date')
        if due is None:
            t_out['due_date'] = None
        elif isinstance(due, (date, datetime)):
            t_out['due_date'] = due.date() if isinstance(due, datetime) else due
        else:
            # attempt parse ISO
            try:
                t_out['due_date'] = datetime.fromisoformat(str(due)).date()
            except Exception:
                t_out['due_date'] = None

        try:
            t_out['estimated_hours'] = float(t.get('estimated_hours')) if t.get('estimated_hours') is not None else 4.0
        except Exception:
            t_out['estimated_hours'] = 4.0

        try:
            imp = int(t.get('importance')) if t.get('importance') is not None else 5
            t_out['importance'] = max(1, min(10, imp))
        except Exception:
            t_out['importance'] = 5

        deps = t.get('dependencies') or []
        t_out['dependencies'] = [str(x) for x in deps]
        return t_out

    def _urgency_score(self, due_date: Optional[date]) -> Tuple[float, Optional[int]]:
        """
        Returns urgency score 0-100 and days_diff = (due - today)
        Uses exponential decay: score = 100 * exp(-0.1 * days_diff) for days_diff >=0
        Overdue -> base of 100 (then overdue bonus applied separately)
        """
        if due_date is None:
            return 10.0, None
        days_diff = (due_date - self.today).days
        if days_diff < 0:
            return 100.0, days_diff
        score = 100.0 * math.exp(-0.1 * days_diff)
        return score, days_diff

    def _importance_score(self, importance: int) -> float:
        return (max(1, min(10, importance)) / 10.0) * 100.0

    def _effort_score(self, est_hours: float) -> float:
        # inverted logarithmic-like: 100 * (1 / (1 + 0.1 * h))
        h = max(0.0, float(est_hours))
        return 100.0 * (1.0 / (1.0 + 0.1 * h))

    def _dependency_score(self, blocked_count: int) -> float:
        # saturation curve: 100 * (1 - exp(-alpha * blocked))
        alpha = 0.7
        return 100.0 * (1.0 - math.exp(-alpha * max(0, int(blocked_count))))

    def _compute_blocked_counts(self) -> Dict[str, int]:
        # For every task, count how many other tasks depend on it
        counts = {tid: 0 for tid in self.tasks_by_id.keys()}
        for tid, task in self.tasks_by_id.items():
            for dep in task.get('dependencies', []):
                if dep in counts:
                    counts[dep] += 1
        return counts

    def _detect_cycles(self) -> List[List[str]]:
        # Standard DFS cycle detection, returns list of cycles (list of node ids)
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {tid: WHITE for tid in self.tasks_by_id.keys()}
        parent = {}
        cycles: List[List[str]] = []

        def dfs(u: str):
            color[u] = GRAY
            for v in self.tasks_by_id[u].get('dependencies', []):
                if v not in self.tasks_by_id:
                    continue
                if color[v] == WHITE:
                    parent[v] = u
                    dfs(v)
                elif color[v] == GRAY:
                    # found cycle: reconstruct
                    cycle = [v]
                    cur = u
                    while cur != v and cur in parent:
                        cycle.append(cur)
                        cur = parent[cur]
                    cycle.append(v)
                    cycle.reverse()
                    cycles.append(cycle)
            color[u] = BLACK

        for node in list(self.tasks_by_id.keys()):
            if color[node] == WHITE:
                parent[node] = None
                dfs(node)
        # Deduplicate cycles (optional)
        unique = []
        seen_sets = set()
        for c in cycles:
            s = tuple(c)
            ss = tuple(sorted(c))
            if ss not in seen_sets:
                seen_sets.add(ss)
                unique.append(c)
        return unique

    def _label(self, score: float) -> str:
        if score >= 75:
            return 'High'
        if score >= 40:
            return 'Medium'
        return 'Low'

    def _generate_reason(self, u: float, i: float, e: float, d: float, days_diff: Optional[int]) -> str:
        factors = {'Urgency': u, 'Importance': i, 'Quick Win': e, 'Blocker': d}
        primary = max(factors.items(), key=lambda kv: kv[1])[0]
        if days_diff is not None and days_diff < 0:
            return f"Overdue by {abs(days_diff)} days; prioritized with importance-scaling."
        if primary == 'Blocker' and d > 50:
            return "This task blocks other work — prioritize to unlock progress."
        if primary == 'Quick Win' and e > 80:
            return "Quick win: small effort, easy to finish."
        return f"Prioritized mainly for {primary.lower()}."

