# tasks/tests/test_scorer.py
from datetime import date, timedelta
from tasks.services.scorer import TaskScorer

def test_overdue_escalation_scaled_by_importance():
    today = date.today()
    t_overdue_low = {'id': 'a', 'title': 'typo', 'due_date': (today - timedelta(days=3)).isoformat(), 'estimated_hours': 0.5, 'importance': 1}
    t_due_soon_high = {'id': 'b', 'title': 'server', 'due_date': (today + timedelta(days=1)).isoformat(), 'estimated_hours': 4, 'importance': 10}
    scorer = TaskScorer([t_overdue_low, t_due_soon_high], strategy='smart_balance')
    results, cycles = scorer.analyze()
    # server should score higher than overdue tiny-importance typo
    assert any(r['id']=='b' and r['score'] > next(x for x in results if x['id']=='a')['score'] for r in results)

def test_dependency_boost_and_block_counts():
    t_a = {'id': 'A', 'title': 'A', 'dependencies': []}
    t_b = {'id': 'B', 'title': 'B', 'dependencies': ['A']}
    t_c = {'id': 'C', 'title': 'C', 'dependencies': ['A']}
    scorer = TaskScorer([t_a, t_b, t_c])
    results, cycles = scorer.analyze()
    comp_a = next(r for r in results if r['id']=='A')['components']
    assert comp_a['dependency'] > 0

def test_cycle_detection_penalty():
    t1 = {'id': '1', 'dependencies': ['2']}
    t2 = {'id': '2', 'dependencies': ['1']}
    scorer = TaskScorer([t1, t2])
    results, cycles = scorer.analyze()
    # cycles must be non-empty and both tasks get dependency 0 and warning
    assert len(cycles) >= 1
    for r in results:
        assert r['components']['dependency'] == 0
        assert 'circular_dependency' in r['warnings']
