# backend/tasks/views.py
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone

from .models import Task
from .services.scorer import TaskScorer

# Helper: normalize incoming task dicts safely
def _normalize_input_task(t):
    return {
        'id': str(t.get('id') or t.get('pk') or ''),   # require id
        'title': t.get('title') or '',
        'due_date': t.get('due_date'),  # Scorer should parse/handle invalid formats
        'estimated_hours': t.get('estimated_hours') or t.get('estimate') or 4,
        'importance': t.get('importance') or 5,
        'dependencies': t.get('dependencies') or []
    }

class AnalyzeTasksView(APIView):
    """
    POST /api/tasks/analyze/
    Request body: { "strategy": "...", "tasks": [...], "no_persist": true/false }
    Query params:
      - scope=input|db|all  (default input) -- controls which tasks are returned in response
      - no_persist=true     (also accepted in JSON body) -- if true, do not write to DB
    By default: persist tasks and return only input-scored tasks.
    """
    def post(self, request, *args, **kwargs):
        payload = request.data or {}
        strategy = payload.get('strategy', 'smart_balance')
        input_tasks_raw = payload.get('tasks', [])
        # allow no_persist in body or query param
        no_persist = payload.get('no_persist') or request.query_params.get('no_persist') in ['true', '1', 'True']
        scope = request.query_params.get('scope', 'input')  # input|db|all

        # Normalize input list
        input_tasks = []
        for t in input_tasks_raw:
            nt = _normalize_input_task(t)
            if not nt['id']:
                # skip tasks without id; or you could generate one
                continue
            input_tasks.append(nt)

        scorer = TaskScorer(input_tasks, strategy=strategy)
        scored_results, cycles = scorer.analyze()  # returns (list, cycles)

        # Persist results to DB unless no_persist
        if not no_persist:
            # Save/update tasks (in one transaction)
            with transaction.atomic():
                for r in scored_results:
                    # Build fields for save
                    tid = r.get('id')
                    defaults = {
                        'title': r.get('title') or '',
                        'last_score': r.get('score'),
                        'last_components': r.get('components') or {},
                        'updated_at': timezone.now(),
                    }
                    # update_or_create by id; assumes Task.id is a CharField primary key
                    Task.objects.update_or_create(id=tid, defaults=defaults)

        # Determine response tasks according to scope
        if scope == 'input':
            response_tasks = [r for r in scored_results if r.get('id') in {t['id'] for t in input_tasks}]
        elif scope == 'db':
            # Return top 50 tasks from DB sorted by last_score desc
            qs = Task.objects.all().order_by('-last_score')[:50]
            response_tasks = []
            for obj in qs:
                response_tasks.append({
                    'id': obj.id,
                    'title': obj.title,
                    'components': obj.last_components or {},
                    'score': obj.last_score,
                    'priority': None,
                    'explanation': None,
                    'warnings': []
                })
        elif scope == 'all':
            # Merge both: DB top tasks plus input tasks (unique by id)
            db_qs = Task.objects.all().order_by('-last_score')[:200]
            db_map = {o.id: {
                'id': o.id,
                'title': o.title,
                'components': o.last_components or {},
                'score': o.last_score,
                'priority': None,
                'explanation': None,
                'warnings': []
            } for o in db_qs}
            # start with input (scored_results) then append DB entries not in input
            response_tasks = []
            input_ids = set()
            for r in scored_results:
                response_tasks.append(r)
                input_ids.add(r.get('id'))
            for did, dobj in db_map.items():
                if did not in input_ids:
                    response_tasks.append(dobj)
        else:
            # unknown scope -> default to input
            response_tasks = [r for r in scored_results if r.get('id') in {t['id'] for t in input_tasks}]

        meta = {
            'strategy': strategy,
            'cycles': cycles,
            'scope': scope,
            'no_persist': bool(no_persist),
            'count': len(response_tasks)
        }
        return Response({'meta': meta, 'tasks': response_tasks}, status=status.HTTP_200_OK)


class SuggestTasksView(APIView):
    """
    GET /api/tasks/suggest/
    Query params:
      - n=3      number of tasks to return
      - rescore=true|false  if true, recompute scores for DB tasks (uses TaskScorer on DB rows)
    """
    def get(self, request, *args, **kwargs):
        n = int(request.query_params.get('n', 3))
        rescore = request.query_params.get('rescore') in ['true', '1', 'True']

        if not rescore:
            qs = Task.objects.all().order_by('-last_score')[:n]
            tasks = [{
                'id': t.id,
                'title': t.title,
                'components': t.last_components or {},
                'score': t.last_score
            } for t in qs]
            return Response({'meta': {'rescore': False}, 'tasks': tasks})

        # rescore: fetch DB tasks, convert to dicts, run TaskScorer
        db_tasks = list(Task.objects.all().values('id', 'title', 'last_components', 'last_score')[:1000])
        # Convert to scorer input format: last_components may not have original fields; attempt reasonable defaults
        scorer_input = []
        for d in db_tasks:
            scorer_input.append({
                'id': d['id'],
                'title': d.get('title') or '',
                # we do not have original due_date/estimated_hours/importance in last_components reliably,
                # so treat as missing; scorer must handle missing gracefully
                'due_date': None,
                'estimated_hours': None,
                'importance': None,
                'dependencies': []
            })
        scorer = TaskScorer(scorer_input)
        results, cycles = scorer.analyze()
        return Response({'meta': {'rescore': True, 'cycles': cycles}, 'tasks': results[:n]})
