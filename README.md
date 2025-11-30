# Smart Task Analyzer - Backend

A Flask-based REST API that intelligently scores and prioritizes tasks based on multiple factors.

## Features

### Core Algorithm
- **Smart Priority Scoring**: Considers urgency, importance, effort, and dependencies
- **Multiple Strategies**: 
  - Smart Balance: Balanced approach (default)
  - Fastest Wins: Prioritize low-effort tasks
  - High Impact: Prioritize importance
  - Deadline Driven: Prioritize by due date

### Edge Case Handling
- ✅ Past-due tasks (weighted appropriately)
- ✅ Missing or invalid data (defaults applied)
- ✅ Circular dependency detection
- ✅ Configurable algorithm weights per strategy

## Installation

1. Install Python 3.8 or higher
2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Server

```bash
python app.py
```

The server will start at `http://localhost:5000`

## API Endpoints

### POST /api/tasks/analyze/
Analyze and sort tasks by priority.

**Request:**
```json
{
  "tasks": [
    {
      "id": "task1",
      "title": "Fix login bug",
      "due_date": "2025-11-30",
      "estimated_hours": 3,
      "importance": 8,
      "dependencies": []
    }
  ],
  "strategy": "smart_balance"
}
```

**Response:**
```json
{
  "tasks": [...],
  "errors": [],
  "strategy": "smart_balance",
  "total_tasks": 1
}
```

### POST /api/tasks/suggest/
Get top 3 task suggestions with explanations.

**Request:** Same as analyze endpoint

**Response:**
```json
{
  "suggestions": [
    {
      "task": {...},
      "score": 95.5,
      "explanation": "⚠️ OVERDUE by 2 days • ⭐ High importance (8/10)",
      "priority_level": "Critical"
    }
  ],
  "count": 3
}
```

### GET /api/health/
Health check endpoint.

## Algorithm Details

### Priority Score Calculation

Each task receives a score from 0-100+ based on:

1. **Urgency Score (0-100+)**
   - Past due: 100+ (increases with days overdue)
   - Due today: 100
   - Due tomorrow: 90
   - Due in 3 days: 80
   - Due in 7 days: 60
   - Due in 14 days: 40
   - Due in 30 days: 20
   - Further: Decreases gradually

2. **Importance Score (0-100)**
   - User rating (1-10) scaled to 0-100

3. **Effort Score (0-100)**
   - Inverse relationship: less effort = higher score
   - ≤1h: 100
   - ≤2h: 80
   - ≤4h: 60
   - ≤8h: 40
   - ≤16h: 20
   - >16h: 10

4. **Dependency Score**
   - +15 points per task that depends on this task

### Strategy Weights

**Smart Balance:**
- Urgency: 30%
- Importance: 35%
- Effort: 15%
- Dependencies: 20%

**Fastest Wins:**
- Effort: 50%
- Urgency: 20%
- Importance: 20%
- Dependencies: 10%

**High Impact:**
- Importance: 60%
- Dependencies: 20%
- Urgency: 15%
- Effort: 5%

**Deadline Driven:**
- Urgency: 60%
- Importance: 20%
- Dependencies: 15%
- Effort: 5%

## Error Handling

The API handles:
- Missing required fields (applies defaults)
- Invalid data types (converts or defaults)
- Invalid date formats
- Circular dependencies (detected and reported)
- Malformed JSON requests

## Testing

Example test data is available in the frontend for quick testing.
