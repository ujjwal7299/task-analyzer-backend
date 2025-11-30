"""
Smart Task Analyzer - Core Algorithm Module

This module implements intelligent task prioritization based on multiple factors:
- Urgency (due date proximity)
- Importance (user-provided rating)
- Effort (estimated hours)
- Dependencies (blocking other tasks)
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Set
from enum import Enum
import uuid


class SortingStrategy(Enum):
    """Available sorting strategies for task prioritization"""
    SMART_BALANCE = "smart_balance"
    FASTEST_WINS = "fastest_wins"
    HIGH_IMPACT = "high_impact"
    DEADLINE_DRIVEN = "deadline_driven"


class TaskAnalyzer:
    """
    Analyzes and prioritizes tasks based on multiple factors.
    Handles edge cases like circular dependencies, missing data, and past-due tasks.
    """
    
    def __init__(self):
        self.current_date = datetime.now()
    
    def analyze_tasks(self, tasks: List[Dict[str, Any]], strategy: SortingStrategy) -> Dict[str, Any]:
        """
        Analyze a list of tasks and return them sorted by priority.
        
        Args:
            tasks: List of task dictionaries
            strategy: Sorting strategy to use
            
        Returns:
            Dictionary with sorted tasks and any errors
        """
        validated_tasks = []
        errors = []
        
        # Validate and normalize tasks
        for idx, task in enumerate(tasks):
            validation_result = self._validate_task(task, idx)
            if validation_result['valid']:
                validated_tasks.append(validation_result['task'])
            else:
                errors.extend(validation_result['errors'])
        
        # Detect circular dependencies
        circular_deps = self._detect_circular_dependencies(validated_tasks)
        if circular_deps:
            errors.append({
                'type': 'circular_dependency',
                'message': f'Circular dependencies detected: {circular_deps}'
            })
        
        # Calculate dependency counts (how many tasks depend on each task)
        dependency_counts = self._calculate_dependency_counts(validated_tasks)
        
        # Calculate scores for each task
        for task in validated_tasks:
            score_result = self._calculate_priority_score(
                task, 
                strategy, 
                dependency_counts.get(task.get('id'), 0)
            )
            task['priority_score'] = score_result['score']
            task['score_breakdown'] = score_result['breakdown']
            task['priority_level'] = self._get_priority_level(score_result['score'])
        
        # Sort tasks by priority score (highest first)
        sorted_tasks = sorted(validated_tasks, key=lambda x: x['priority_score'], reverse=True)
        
        return {
            'tasks': sorted_tasks,
            'errors': errors,
            'strategy': strategy.value,
            'total_tasks': len(sorted_tasks)
        }
    
    def get_suggestions(self, tasks: List[Dict[str, Any]], strategy: SortingStrategy, top_n: int = 3) -> List[Dict[str, Any]]:
        """
        Get top N task suggestions with detailed explanations.
        
        Args:
            tasks: List of task dictionaries
            strategy: Sorting strategy to use
            top_n: Number of suggestions to return
            
        Returns:
            List of task suggestions with explanations
        """
        analysis_result = self.analyze_tasks(tasks, strategy)
        sorted_tasks = analysis_result['tasks']
        
        suggestions = []
        for task in sorted_tasks[:top_n]:
            explanation = self._generate_explanation(task, strategy)
            suggestions.append({
                'task': task,
                'score': task['priority_score'],
                'explanation': explanation,
                'priority_level': task['priority_level']
            })
        
        return suggestions
    
    def _validate_task(self, task: Dict[str, Any], index: int) -> Dict[str, Any]:
        """
        Validate and normalize a task object.
        
        Returns:
            Dictionary with 'valid' flag, normalized 'task', and 'errors' list
        """
        errors = []
        
        # Ensure task has an ID
        if 'id' not in task or not task['id']:
            task['id'] = f"task_{index}_{uuid.uuid4().hex[:8]}"
        
        # Validate title
        if 'title' not in task or not task['title']:
            errors.append({
                'task_id': task.get('id'),
                'field': 'title',
                'message': 'Task title is required'
            })
            task['title'] = f"Untitled Task {index + 1}"
        
        # Validate and parse due_date
        if 'due_date' not in task or not task['due_date']:
            # Default to 7 days from now if missing
            task['due_date'] = (self.current_date + timedelta(days=7)).strftime('%Y-%m-%d')
            errors.append({
                'task_id': task.get('id'),
                'field': 'due_date',
                'message': 'Due date missing, defaulted to 7 days from now'
            })
        else:
            try:
                # Validate date format
                datetime.strptime(task['due_date'], '%Y-%m-%d')
            except ValueError:
                errors.append({
                    'task_id': task.get('id'),
                    'field': 'due_date',
                    'message': f'Invalid date format: {task["due_date"]}. Using default.'
                })
                task['due_date'] = (self.current_date + timedelta(days=7)).strftime('%Y-%m-%d')
        
        # Validate estimated_hours
        if 'estimated_hours' not in task:
            task['estimated_hours'] = 2  # Default to 2 hours
            errors.append({
                'task_id': task.get('id'),
                'field': 'estimated_hours',
                'message': 'Estimated hours missing, defaulted to 2'
            })
        else:
            try:
                task['estimated_hours'] = float(task['estimated_hours'])
                if task['estimated_hours'] <= 0:
                    task['estimated_hours'] = 1
                    errors.append({
                        'task_id': task.get('id'),
                        'field': 'estimated_hours',
                        'message': 'Estimated hours must be positive, defaulted to 1'
                    })
            except (ValueError, TypeError):
                task['estimated_hours'] = 2
                errors.append({
                    'task_id': task.get('id'),
                    'field': 'estimated_hours',
                    'message': 'Invalid estimated hours, defaulted to 2'
                })
        
        # Validate importance
        if 'importance' not in task:
            task['importance'] = 5  # Default to medium importance
            errors.append({
                'task_id': task.get('id'),
                'field': 'importance',
                'message': 'Importance missing, defaulted to 5'
            })
        else:
            try:
                task['importance'] = int(task['importance'])
                if task['importance'] < 1 or task['importance'] > 10:
                    task['importance'] = max(1, min(10, task['importance']))
                    errors.append({
                        'task_id': task.get('id'),
                        'field': 'importance',
                        'message': 'Importance must be 1-10, clamped to valid range'
                    })
            except (ValueError, TypeError):
                task['importance'] = 5
                errors.append({
                    'task_id': task.get('id'),
                    'field': 'importance',
                    'message': 'Invalid importance value, defaulted to 5'
                })
        
        # Validate dependencies
        if 'dependencies' not in task:
            task['dependencies'] = []
        elif not isinstance(task['dependencies'], list):
            task['dependencies'] = []
            errors.append({
                'task_id': task.get('id'),
                'field': 'dependencies',
                'message': 'Dependencies must be a list, defaulted to empty'
            })
        
        return {
            'valid': True,  # We always return valid after normalization
            'task': task,
            'errors': errors
        }
    
    def _calculate_dependency_counts(self, tasks: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Calculate how many tasks depend on each task (blocking count).
        Tasks that block more tasks should have higher priority.
        """
        dependency_counts = {}
        task_ids = {task['id'] for task in tasks}
        
        for task in tasks:
            for dep_id in task.get('dependencies', []):
                if dep_id in task_ids:
                    dependency_counts[dep_id] = dependency_counts.get(dep_id, 0) + 1
        
        return dependency_counts
    
    def _detect_circular_dependencies(self, tasks: List[Dict[str, Any]]) -> Optional[str]:
        """
        Detect circular dependencies using depth-first search.
        Returns description of circular dependency if found, None otherwise.
        """
        task_map = {task['id']: task for task in tasks}
        visited = set()
        rec_stack = set()
        
        def has_cycle(task_id: str, path: List[str]) -> Optional[List[str]]:
            if task_id not in task_map:
                return None
            
            visited.add(task_id)
            rec_stack.add(task_id)
            path.append(task_id)
            
            for dep_id in task_map[task_id].get('dependencies', []):
                if dep_id not in visited:
                    cycle = has_cycle(dep_id, path.copy())
                    if cycle:
                        return cycle
                elif dep_id in rec_stack:
                    # Found a cycle
                    cycle_start = path.index(dep_id)
                    return path[cycle_start:] + [dep_id]
            
            rec_stack.remove(task_id)
            return None
        
        for task in tasks:
            if task['id'] not in visited:
                cycle = has_cycle(task['id'], [])
                if cycle:
                    return ' -> '.join(cycle)
        
        return None
    
    def _calculate_priority_score(
        self, 
        task: Dict[str, Any], 
        strategy: SortingStrategy,
        blocking_count: int
    ) -> Dict[str, Any]:
        """
        Calculate priority score based on the selected strategy.
        
        Returns:
            Dictionary with 'score' and 'breakdown' of score components
        """
        # Calculate individual components
        urgency_score = self._calculate_urgency_score(task['due_date'])
        importance_score = task['importance'] * 10  # Scale to 0-100
        effort_score = self._calculate_effort_score(task['estimated_hours'])
        dependency_score = blocking_count * 15  # Each blocked task adds 15 points
        
        # Apply strategy-specific weighting
        if strategy == SortingStrategy.SMART_BALANCE:
            # Balanced approach considering all factors
            score = (
                urgency_score * 0.30 +      # 30% weight on urgency
                importance_score * 0.35 +    # 35% weight on importance
                effort_score * 0.15 +        # 15% weight on effort (quick wins)
                dependency_score * 0.20      # 20% weight on dependencies
            )
        elif strategy == SortingStrategy.FASTEST_WINS:
            # Prioritize low-effort tasks
            score = (
                effort_score * 0.50 +        # 50% weight on effort
                urgency_score * 0.20 +       # 20% weight on urgency
                importance_score * 0.20 +    # 20% weight on importance
                dependency_score * 0.10      # 10% weight on dependencies
            )
        elif strategy == SortingStrategy.HIGH_IMPACT:
            # Prioritize importance above all
            score = (
                importance_score * 0.60 +    # 60% weight on importance
                dependency_score * 0.20 +    # 20% weight on dependencies
                urgency_score * 0.15 +       # 15% weight on urgency
                effort_score * 0.05          # 5% weight on effort
            )
        elif strategy == SortingStrategy.DEADLINE_DRIVEN:
            # Prioritize based on due date
            score = (
                urgency_score * 0.60 +       # 60% weight on urgency
                importance_score * 0.20 +    # 20% weight on importance
                dependency_score * 0.15 +    # 15% weight on dependencies
                effort_score * 0.05          # 5% weight on effort
            )
        else:
            # Default to smart balance
            score = (
                urgency_score * 0.30 +
                importance_score * 0.35 +
                effort_score * 0.15 +
                dependency_score * 0.20
            )
        
        return {
            'score': round(score, 2),
            'breakdown': {
                'urgency': round(urgency_score, 2),
                'importance': round(importance_score, 2),
                'effort': round(effort_score, 2),
                'dependency': round(dependency_score, 2),
                'blocking_count': blocking_count
            }
        }
    
    def _calculate_urgency_score(self, due_date_str: str) -> float:
        """
        Calculate urgency score based on due date.
        Past-due tasks get maximum urgency.
        Score decreases as due date gets further away.
        
        Returns: Score from 0-100
        """
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d')
            days_until_due = (due_date - self.current_date).days
            
            if days_until_due < 0:
                # Past due - maximum urgency plus penalty for each day overdue
                return min(100, 100 + abs(days_until_due) * 5)
            elif days_until_due == 0:
                # Due today
                return 100
            elif days_until_due <= 1:
                # Due tomorrow
                return 90
            elif days_until_due <= 3:
                # Due within 3 days
                return 80
            elif days_until_due <= 7:
                # Due within a week
                return 60
            elif days_until_due <= 14:
                # Due within 2 weeks
                return 40
            elif days_until_due <= 30:
                # Due within a month
                return 20
            else:
                # Due far in the future
                return max(0, 20 - (days_until_due - 30) / 10)
        except:
            return 50  # Default to medium urgency if date parsing fails
    
    def _calculate_effort_score(self, estimated_hours: float) -> float:
        """
        Calculate effort score. Lower effort = higher score (quick wins).
        
        Returns: Score from 0-100
        """
        # Inverse relationship: less effort = higher score
        if estimated_hours <= 1:
            return 100
        elif estimated_hours <= 2:
            return 80
        elif estimated_hours <= 4:
            return 60
        elif estimated_hours <= 8:
            return 40
        elif estimated_hours <= 16:
            return 20
        else:
            return 10
    
    def _get_priority_level(self, score: float) -> str:
        """
        Convert numeric score to priority level label.
        """
        if score >= 80:
            return "Critical"
        elif score >= 60:
            return "High"
        elif score >= 40:
            return "Medium"
        else:
            return "Low"
    
    def _generate_explanation(self, task: Dict[str, Any], strategy: SortingStrategy) -> str:
        """
        Generate human-readable explanation for why a task was prioritized.
        """
        explanations = []
        breakdown = task.get('score_breakdown', {})
        
        # Analyze urgency
        try:
            due_date = datetime.strptime(task['due_date'], '%Y-%m-%d')
            days_until_due = (due_date - self.current_date).days
            
            if days_until_due < 0:
                explanations.append(f"⚠️ OVERDUE by {abs(days_until_due)} day(s)")
            elif days_until_due == 0:
                explanations.append("📅 Due TODAY")
            elif days_until_due == 1:
                explanations.append("📅 Due TOMORROW")
            elif days_until_due <= 3:
                explanations.append(f"📅 Due in {days_until_due} days")
        except:
            pass
        
        # Analyze importance
        if task['importance'] >= 8:
            explanations.append(f"⭐ High importance ({task['importance']}/10)")
        
        # Analyze effort
        if task['estimated_hours'] <= 2:
            explanations.append(f"⚡ Quick win ({task['estimated_hours']}h)")
        elif task['estimated_hours'] >= 8:
            explanations.append(f"🔨 Large effort ({task['estimated_hours']}h)")
        
        # Analyze dependencies
        blocking_count = breakdown.get('blocking_count', 0)
        if blocking_count > 0:
            explanations.append(f"🔗 Blocks {blocking_count} other task(s)")
        
        # Add strategy-specific context
        if strategy == SortingStrategy.FASTEST_WINS:
            explanations.append("🎯 Prioritized for quick completion")
        elif strategy == SortingStrategy.HIGH_IMPACT:
            explanations.append("🎯 Prioritized for high impact")
        elif strategy == SortingStrategy.DEADLINE_DRIVEN:
            explanations.append("🎯 Prioritized by deadline")
        
        return " • ".join(explanations) if explanations else "Standard priority task"
