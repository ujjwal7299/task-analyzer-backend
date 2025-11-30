from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, timedelta
import json
from typing import List, Dict, Any, Optional
from task_analyzer import TaskAnalyzer, SortingStrategy

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend communication

# Initialize the task analyzer
analyzer = TaskAnalyzer()


@app.route('/api/tasks/analyze/', methods=['POST'])
def analyze_tasks():
    """
    Accept a list of tasks and return them sorted by priority score.
    
    Request body:
    {
        "tasks": [...],
        "strategy": "smart_balance" | "fastest_wins" | "high_impact" | "deadline_driven"
    }
    
    Response:
    {
        "tasks": [...],  # Sorted tasks with scores
        "errors": [...]  # Any validation errors
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'tasks' not in data:
            return jsonify({
                'error': 'Missing tasks data',
                'message': 'Request must include a "tasks" array'
            }), 400
        
        tasks = data.get('tasks', [])
        strategy = data.get('strategy', 'smart_balance')
        
        # Validate strategy
        valid_strategies = ['smart_balance', 'fastest_wins', 'high_impact', 'deadline_driven']
        if strategy not in valid_strategies:
            return jsonify({
                'error': 'Invalid strategy',
                'message': f'Strategy must be one of: {", ".join(valid_strategies)}'
            }), 400
        
        # Analyze and sort tasks
        result = analyzer.analyze_tasks(tasks, SortingStrategy(strategy))
        
        return jsonify(result), 200
        
    except json.JSONDecodeError:
        return jsonify({
            'error': 'Invalid JSON',
            'message': 'Request body must be valid JSON'
        }), 400
    except Exception as e:
        return jsonify({
            'error': 'Server error',
            'message': str(e)
        }), 500


@app.route('/api/tasks/suggest/', methods=['GET', 'POST'])
def suggest_tasks():
    """
    Return the top 3 tasks the user should work on today with explanations.
    
    For POST requests, accepts tasks in request body.
    For GET requests, uses previously analyzed tasks (if any).
    
    Response:
    {
        "suggestions": [
            {
                "task": {...},
                "score": 95.5,
                "explanation": "This task is overdue by 2 days..."
            }
        ]
    }
    """
    try:
        if request.method == 'POST':
            data = request.get_json()
            if not data or 'tasks' not in data:
                return jsonify({
                    'error': 'Missing tasks data',
                    'message': 'Request must include a "tasks" array'
                }), 400
            
            tasks = data.get('tasks', [])
            strategy = data.get('strategy', 'smart_balance')
        else:
            # For GET requests, return error asking for POST
            return jsonify({
                'error': 'Method not supported',
                'message': 'Please use POST method with tasks data'
            }), 405
        
        # Get suggestions
        suggestions = analyzer.get_suggestions(tasks, SortingStrategy(strategy), top_n=3)
        
        return jsonify({
            'suggestions': suggestions,
            'count': len(suggestions)
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Server error',
            'message': str(e)
        }), 500


@app.route('/api/tasks/eisenhower/', methods=['POST'])
def eisenhower_matrix():
    """
    BONUS: Return tasks organized in Eisenhower Matrix format.
    Categorizes tasks into 4 quadrants based on urgency and importance.
    
    Quadrants:
    - Q1 (Do First): Urgent + Important
    - Q2 (Schedule): Not Urgent + Important
    - Q3 (Delegate): Urgent + Not Important
    - Q4 (Eliminate): Not Urgent + Not Important
    
    Request body:
    {
        "tasks": [...],
        "strategy": "smart_balance" (optional)
    }
    
    Response:
    {
        "matrix": {
            "q1_do_first": [...],
            "q2_schedule": [...],
            "q3_delegate": [...],
            "q4_eliminate": [...]
        },
        "summary": {...}
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'tasks' not in data:
            return jsonify({
                'error': 'Missing tasks data',
                'message': 'Request must include a "tasks" array'
            }), 400
        
        tasks = data.get('tasks', [])
        strategy = data.get('strategy', 'smart_balance')
        
        # Analyze tasks first
        analysis_result = analyzer.analyze_tasks(tasks, SortingStrategy(strategy))
        analyzed_tasks = analysis_result['tasks']
        
        # Categorize into Eisenhower Matrix quadrants
        matrix = {
            'q1_do_first': [],      # Urgent + Important
            'q2_schedule': [],      # Not Urgent + Important
            'q3_delegate': [],      # Urgent + Not Important
            'q4_eliminate': []      # Not Urgent + Not Important
        }
        
        for task in analyzed_tasks:
            urgency_score = task['score_breakdown']['urgency']
            importance = task['importance']
            
            # Thresholds: Urgent if urgency > 60, Important if importance >= 7
            is_urgent = urgency_score > 60
            is_important = importance >= 7
            
            if is_urgent and is_important:
                matrix['q1_do_first'].append(task)
            elif not is_urgent and is_important:
                matrix['q2_schedule'].append(task)
            elif is_urgent and not is_important:
                matrix['q3_delegate'].append(task)
            else:
                matrix['q4_eliminate'].append(task)
        
        # Generate summary
        summary = {
            'q1_count': len(matrix['q1_do_first']),
            'q2_count': len(matrix['q2_schedule']),
            'q3_count': len(matrix['q3_delegate']),
            'q4_count': len(matrix['q4_eliminate']),
            'total_tasks': len(analyzed_tasks),
            'recommendation': _get_eisenhower_recommendation(matrix)
        }
        
        return jsonify({
            'matrix': matrix,
            'summary': summary,
            'strategy': strategy
        }), 200
        
    except Exception as e:
        return jsonify({
            'error': 'Server error',
            'message': str(e)
        }), 500


def _get_eisenhower_recommendation(matrix):
    """Generate recommendation based on Eisenhower Matrix distribution"""
    q1_count = len(matrix['q1_do_first'])
    q2_count = len(matrix['q2_schedule'])
    q3_count = len(matrix['q3_delegate'])
    q4_count = len(matrix['q4_eliminate'])
    
    if q1_count > 5:
        return "You have many urgent+important tasks. Focus on Q1 first, then work on Q2 to prevent future crises."
    elif q2_count > q1_count * 2:
        return "Good balance! You're focusing on important but not urgent tasks. This prevents future crises."
    elif q3_count > 3:
        return "Consider delegating Q3 tasks. They're urgent but not important to your goals."
    elif q4_count > 5:
        return "You have many low-priority tasks. Consider eliminating or postponing Q4 tasks."
    else:
        return "Well-balanced task distribution. Focus on Q1, then Q2, delegate Q3, minimize Q4."


@app.route('/api/health/', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    }), 200


@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'error': 'Not found',
        'message': 'The requested endpoint does not exist'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        'error': 'Internal server error',
        'message': 'An unexpected error occurred'
    }), 500


if __name__ == '__main__':
    import os
    
    # Get port from environment variable (for deployment) or use 5000 for local
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FLASK_ENV', 'development') == 'development'
    
    print("=" * 60)
    print("🚀 Smart Task Analyzer API Server")
    print("=" * 60)
    print(f"Server running at: http://0.0.0.0:{port}")
    print(f"Environment: {'Development' if debug_mode else 'Production'}")
    print("\nAvailable endpoints:")
    print("  POST /api/tasks/analyze/    - Analyze and sort tasks")
    print("  POST /api/tasks/suggest/    - Get top 3 task suggestions")
    print("  POST /api/tasks/eisenhower/ - Eisenhower Matrix view")
    print("  GET  /api/health/           - Health check")
    print("=" * 60)
    
    app.run(debug=debug_mode, host='0.0.0.0', port=port)
