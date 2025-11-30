# 📘 Prioritiq — Intelligent Task Prioritization Engine

A full-stack Django + Vanilla JS application for automated task scoring, prioritization, and dependency-aware scheduling.

Prioritiq analyzes tasks using a multi-factor scoring engine that weighs:

- **Urgency**
- **Importance**
- **Effort**
- **Dependencies**
- **Overdue penalties** (importance-scaled)
- **Smart strategies** (Fastest Wins, High Impact, Deadline Driven, Smart Balance)

The system is optimized for large inputs (500+ tasks) and supports database persistence, cycle detection, and trust-level explanations for each score.

## 🚀 Features

### ✅ Intelligent Scoring Engine
- Weighted scoring based on strategy
- Non-linear urgency decay
- Importance scaling
- Inverted effort-log curve for quick wins
- Dependency saturation using sigmoid
- Priority labels (High / Medium / Low)

### ✅ Cycle Detection (Tarjan-style)
- Detects circular dependencies
- Doesn't crash on cycles — applies penalty and flags warnings

### ✅ Django REST Backend
- `/api/tasks/analyze/` — full scoring
- `/api/tasks/suggest/` — top 3 recommendations from DB
- SQLite persistence
- DRF-based input validation

### ✅ UI/UX Demo
- Clean, minimal front-end
- Trust Toggle (controls explanation verbosity)
- Strategy selector
- Persist-to-DB mode
- JSON input panel & results table

### ✅ Performance Tested
- Handles 500 tasks in ~0.3 seconds
- Stable under repeated load

## 📁 Project Structure

```
task-analyzer/
│
├── backend/
│   ├── task_analyzer/         # Django project
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── tasks/
│       ├── services/
│       │   └── scorer.py     # Task scoring engine (pure Python)
│       ├── models.py
│       ├── views.py
│       ├── serializers.py
│       └── tests.py
│
└── frontend/
    ├── index.html
    ├── styles.css
    └── script.js
```

## 🧠 Algorithm Overview (Important for Report)

### 1. Urgency
Exponential decay:
- Due today → 100
- Due in 7 days → ~50
- Due in 30 days → ~5
- Overdue → 100 + scaled overdue bonus

**Formula:**
```
urgency = 100 * e^(-0.1 * days_remaining)
```

### 2. Importance
Linear scale (1–10 → 10–100).

### 3. Effort
Inverted curve so small tasks are rewarded:
```
effort = 100 * (1 / (1 + 0.1 * estimated_hours))
```

### 4. Dependencies
Sigmoid:
- 1 dependent task → ~50
- 2 → ~75
- 3+ → ~100
- Cycles drop score to 0 and add warning.

### 5. Overdue Bonus
Importance-powered escalation:
```
overdueBonus = min(30, overdue_days * 2) * (importance / 10)
```

This prevents low-importance overdue tasks from beating high-importance ones.

### 6. Final Weighted Score
Based on strategy weights:
```
score = urgency*u + importance*i + effort*e + deps*d + overdueBonus
```

Capped at 100.

## 🧪 API Documentation

### POST `/api/tasks/analyze/`

Analyze a list of tasks and return priorities.

**Request Body:**
```json
{
  "strategy": "smart_balance",
  "tasks": [
    {
      "id": "t1",
      "title": "Fix login",
      "due_date": "2025-02-01",
      "estimated_hours": 3,
      "importance": 8,
      "dependencies": []
    }
  ]
}
```

**Response Example:**
```json
{
  "meta": {
    "strategy": "smart_balance",
    "cycles": []
  },
  "tasks": [
    {
      "id": "t1",
      "score": 92.4,
      "priority": "High",
      "explanation": "Prioritized mainly for urgency.",
      "warnings": []
    }
  ]
}
```

### GET `/api/tasks/suggest/`

Returns top 3 tasks from the stored DB.

**Example:**
```json
{
  "suggestions": [
    {"id":"t1", "score":93.1},
    {"id":"t5", "score":88.2},
    {"id":"t7", "score":87.4}
  ]
}
```

## 🔧 Installation & Setup

### 1. Create and activate virtualenv

**Windows:**
```bash
python -m venv .venv
.\.venv\Scripts\Activate
```

### 2. Install backend dependencies
```bash
pip install django djangorestframework django-cors-headers
```

### 3. Run migrations
```bash
cd backend
python manage.py makemigrations
python manage.py migrate
```

### 4. Start the backend
```bash
python manage.py runserver
```

Server runs at: `http://127.0.0.1:8000/`

### 5. Open front-end

Open `frontend/index.html` in your browser.

## 🧪 Testing

### 1. Unit tests

Run Django tests:
```bash
python manage.py test
```

### 2. Bulk test (500 tasks)

Use provided Python script:
```bash
.\.venv\Scripts\python.exe post_500_bulk.py
```

**Expected:**
- Status: 200
- Time: ~0.3 seconds

### 3. Cycle test

Use:
```json
[
  {"id":"a","dependencies":["b"]},
  {"id":"b","dependencies":["a"]}
]
```

**Expected:**
- No crash
- Warnings present
- `d_score = 0`

### 4. Invalid date test
```json
{"due_date":"not-a-date"}
```

→ System falls back gracefully.

## 🖥️ UI Usage

1. Select Strategy
2. Select Scope (Input Only / Include DB)
3. Paste JSON tasks
4. Enable Persist to DB (optional)
5. Click Analyze
6. View priority table

## 🌈 Color Theme (Prioritiq Branding)

- **Primary Brand:** `#3A59FF`
- **Accent:** `#4F8BFF`
- **Light Background:** `#F5F8FF`
- **Dark Text:** `#0F1A2C`
- **Secondary Grey:** `#7A8799`

**Typography:**
- Heading: Inter / 700
- Body: Inter / 400

## 🏁 Deployment Notes

For deployment:

1. Set `DEBUG = False` in `settings.py`

2. Add allowed hosts:
```python
ALLOWED_HOSTS = ['yourdomain.com']
```

3. Collect static files:
```bash
python manage.py collectstatic
```

4. Serve via:
   - Gunicorn
   - Nginx
   - Render / Railway / DigitalOcean
