from datetime import date, timedelta
from django.urls import reverse
from rest_framework.test import APIClient
from django.test import TestCase
from tasks.models import Task

class TaskAnalyzeSuggestTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_analyze_persists_and_suggests(self):
        today = date.today()
        tasks = [
            {"id": "A", "title": "A task", "due_date": (today + timedelta(days=1)).isoformat(), "estimated_hours": 2, "importance": 9, "dependencies": []},
            {"id": "B", "title": "B task", "due_date": (today - timedelta(days=2)).isoformat(), "estimated_hours": 1, "importance": 1, "dependencies": []},
            {"id": "C", "title": "C task", "due_date": None, "estimated_hours": 5, "importance": 7, "dependencies": ["A"]},
        ]
        resp = self.client.post(reverse('tasks-analyze'), {"strategy":"smart_balance", "tasks": tasks}, format='json')
        assert resp.status_code == 200
        self.assertEqual(Task.objects.count(), 3)
        tA = Task.objects.get(id='A')
        self.assertIsNotNone(tA.last_score)

        resp2 = self.client.get(reverse('tasks-suggest'))
        assert resp2.status_code == 200
        sbody = resp2.json()
        self.assertTrue(len(sbody.get('suggestions', [])) <= 3)

    def test_cycle_detection_does_not_400_and_penalizes(self):
        tasks = [
            {"id": "1", "title": "t1", "dependencies": ["2"]},
            {"id": "2", "title": "t2", "dependencies": ["1"]}
        ]
        resp = self.client.post(reverse('tasks-analyze'), {"tasks": tasks}, format='json')
        assert resp.status_code == 200
        body = resp.json()
        meta = body.get('meta', {})
        self.assertTrue('cycles' in meta and len(meta['cycles']) >= 1)
        returned = body.get('tasks', [])
        for r in returned:
            if r['id'] in ('1','2'):
                self.assertEqual(r['components']['dependency'], 0)
                self.assertIn('circular_dependency', r['warnings'])
