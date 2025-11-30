"""
BONUS: Comprehensive Unit Tests for Task Analyzer
Tests all core functionality including edge cases
"""

import unittest
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path to import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from task_analyzer import TaskAnalyzer, SortingStrategy
from date_intelligence import DateIntelligence


class TestTaskAnalyzer(unittest.TestCase):
    """Test suite for TaskAnalyzer core functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.analyzer = TaskAnalyzer()
        self.today = datetime.now().strftime('%Y-%m-%d')
        self.tomorrow = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
        self.yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
        self.next_week = (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')
    
    def test_basic_task_analysis(self):
        """Test basic task analysis with valid data"""
        tasks = [{
            "id": "task1",
            "title": "Test Task",
            "due_date": self.tomorrow,
            "estimated_hours": 2,
            "importance": 8,
            "dependencies": []
        }]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        self.assertEqual(len(result['tasks']), 1)
        self.assertIn('priority_score', result['tasks'][0])
        self.assertIn('score_breakdown', result['tasks'][0])
        self.assertIn('priority_level', result['tasks'][0])
    
    def test_overdue_task_priority(self):
        """Test that overdue tasks get maximum priority"""
        tasks = [
            {
                "id": "overdue",
                "title": "Overdue Task",
                "due_date": self.yesterday,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": []
            },
            {
                "id": "future",
                "title": "Future Task",
                "due_date": self.next_week,
                "estimated_hours": 2,
                "importance": 10,
                "dependencies": []
            }
        ]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        # Overdue task should have higher urgency score
        overdue_task = next(t for t in result['tasks'] if t['id'] == 'overdue')
        future_task = next(t for t in result['tasks'] if t['id'] == 'future')
        
        self.assertGreater(
            overdue_task['score_breakdown']['urgency'],
            future_task['score_breakdown']['urgency']
        )
    
    def test_missing_data_handling(self):
        """Test that missing data is handled with defaults"""
        tasks = [{
            "title": "Incomplete Task"
            # Missing: id, due_date, estimated_hours, importance, dependencies
        }]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        self.assertEqual(len(result['tasks']), 1)
        task = result['tasks'][0]
        
        # Check defaults were applied
        self.assertIsNotNone(task.get('id'))
        self.assertIsNotNone(task.get('due_date'))
        self.assertEqual(task.get('estimated_hours'), 2)
        self.assertEqual(task.get('importance'), 5)
        self.assertEqual(task.get('dependencies'), [])
        
        # Check errors were reported
        self.assertGreater(len(result['errors']), 0)
    
    def test_circular_dependency_detection(self):
        """Test circular dependency detection"""
        tasks = [
            {
                "id": "A",
                "title": "Task A",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": ["B"]
            },
            {
                "id": "B",
                "title": "Task B",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": ["C"]
            },
            {
                "id": "C",
                "title": "Task C",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": ["A"]  # Creates cycle: A -> B -> C -> A
            }
        ]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        # Should detect circular dependency
        circular_error = next(
            (e for e in result['errors'] if e.get('type') == 'circular_dependency'),
            None
        )
        self.assertIsNotNone(circular_error)
    
    def test_dependency_blocking_score(self):
        """Test that tasks blocking others get higher scores"""
        tasks = [
            {
                "id": "blocker",
                "title": "Blocker Task",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": []
            },
            {
                "id": "dependent1",
                "title": "Dependent 1",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": ["blocker"]
            },
            {
                "id": "dependent2",
                "title": "Dependent 2",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": ["blocker"]
            },
            {
                "id": "independent",
                "title": "Independent Task",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": 5,
                "dependencies": []
            }
        ]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        blocker_task = next(t for t in result['tasks'] if t['id'] == 'blocker')
        independent_task = next(t for t in result['tasks'] if t['id'] == 'independent')
        
        # Blocker should have higher dependency score (blocks 2 tasks)
        self.assertEqual(blocker_task['score_breakdown']['blocking_count'], 2)
        self.assertEqual(independent_task['score_breakdown']['blocking_count'], 0)
        self.assertGreater(
            blocker_task['score_breakdown']['dependency'],
            independent_task['score_breakdown']['dependency']
        )
    
    def test_strategy_differences(self):
        """Test that different strategies produce different results"""
        tasks = [
            {
                "id": "quick",
                "title": "Quick Task",
                "due_date": self.next_week,
                "estimated_hours": 0.5,
                "importance": 3,
                "dependencies": []
            },
            {
                "id": "important",
                "title": "Important Task",
                "due_date": self.next_week,
                "estimated_hours": 10,
                "importance": 10,
                "dependencies": []
            }
        ]
        
        # Fastest Wins should prioritize quick task
        fastest_result = self.analyzer.analyze_tasks(tasks, SortingStrategy.FASTEST_WINS)
        self.assertEqual(fastest_result['tasks'][0]['id'], 'quick')
        
        # High Impact should prioritize important task
        impact_result = self.analyzer.analyze_tasks(tasks, SortingStrategy.HIGH_IMPACT)
        self.assertEqual(impact_result['tasks'][0]['id'], 'important')
    
    def test_effort_score_calculation(self):
        """Test effort score calculation (inverse relationship)"""
        quick_score = self.analyzer._calculate_effort_score(1)
        medium_score = self.analyzer._calculate_effort_score(4)
        long_score = self.analyzer._calculate_effort_score(20)
        
        # Quick tasks should score higher
        self.assertGreater(quick_score, medium_score)
        self.assertGreater(medium_score, long_score)
        
        # Specific thresholds
        self.assertEqual(self.analyzer._calculate_effort_score(1), 100)
        self.assertEqual(self.analyzer._calculate_effort_score(2), 80)
    
    def test_importance_clamping(self):
        """Test that importance values are clamped to 1-10"""
        tasks = [
            {
                "id": "too_high",
                "title": "Task",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": 15,  # Too high
                "dependencies": []
            },
            {
                "id": "too_low",
                "title": "Task",
                "due_date": self.tomorrow,
                "estimated_hours": 2,
                "importance": -5,  # Too low
                "dependencies": []
            }
        ]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        # Values should be clamped
        for task in result['tasks']:
            self.assertGreaterEqual(task['importance'], 1)
            self.assertLessEqual(task['importance'], 10)
    
    def test_priority_level_assignment(self):
        """Test priority level categorization"""
        self.assertEqual(self.analyzer._get_priority_level(95), "Critical")
        self.assertEqual(self.analyzer._get_priority_level(70), "High")
        self.assertEqual(self.analyzer._get_priority_level(50), "Medium")
        self.assertEqual(self.analyzer._get_priority_level(30), "Low")
    
    def test_suggestions_generation(self):
        """Test top N suggestions generation"""
        tasks = [
            {"id": f"task{i}", "title": f"Task {i}", "due_date": self.tomorrow,
             "estimated_hours": 2, "importance": i, "dependencies": []}
            for i in range(1, 11)
        ]
        
        suggestions = self.analyzer.get_suggestions(
            tasks, SortingStrategy.SMART_BALANCE, top_n=3
        )
        
        self.assertEqual(len(suggestions), 3)
        
        # Each suggestion should have required fields
        for suggestion in suggestions:
            self.assertIn('task', suggestion)
            self.assertIn('score', suggestion)
            self.assertIn('explanation', suggestion)
            self.assertIn('priority_level', suggestion)
    
    def test_invalid_date_format(self):
        """Test handling of invalid date formats"""
        tasks = [{
            "id": "task1",
            "title": "Test Task",
            "due_date": "invalid-date",
            "estimated_hours": 2,
            "importance": 5,
            "dependencies": []
        }]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        # Should still process with default date
        self.assertEqual(len(result['tasks']), 1)
        
        # Should report error
        date_error = next(
            (e for e in result['errors'] if e.get('field') == 'due_date'),
            None
        )
        self.assertIsNotNone(date_error)
    
    def test_negative_hours_handling(self):
        """Test handling of negative estimated hours"""
        tasks = [{
            "id": "task1",
            "title": "Test Task",
            "due_date": self.tomorrow,
            "estimated_hours": -5,
            "importance": 5,
            "dependencies": []
        }]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        # Should convert to positive
        self.assertGreater(result['tasks'][0]['estimated_hours'], 0)


class TestDateIntelligence(unittest.TestCase):
    """Test suite for Date Intelligence bonus feature"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.date_intel = DateIntelligence()
    
    def test_weekend_detection(self):
        """Test weekend detection"""
        # Saturday
        saturday = datetime(2025, 11, 29)  # Known Saturday
        self.assertTrue(self.date_intel.is_weekend(saturday))
        
        # Sunday
        sunday = datetime(2025, 11, 30)  # Known Sunday
        self.assertTrue(self.date_intel.is_weekend(sunday))
        
        # Monday
        monday = datetime(2025, 12, 1)  # Known Monday
        self.assertFalse(self.date_intel.is_weekend(monday))
    
    def test_holiday_detection(self):
        """Test holiday detection"""
        # Christmas
        christmas = datetime(2025, 12, 25)
        self.assertTrue(self.date_intel.is_holiday(christmas))
        
        # Regular day
        regular_day = datetime(2025, 3, 15)
        self.assertFalse(self.date_intel.is_holiday(regular_day))
    
    def test_working_day_calculation(self):
        """Test working day calculation"""
        # Monday to Friday (5 working days)
        monday = datetime(2025, 12, 1)
        friday = datetime(2025, 12, 5)
        
        working_days = self.date_intel.get_working_days_until(monday, friday)
        self.assertEqual(working_days, 5)
    
    def test_urgency_adjustment(self):
        """Test urgency adjustment for weekends"""
        # Due date with many weekends should increase urgency
        current = datetime(2025, 11, 28)  # Friday
        due_date = datetime(2025, 12, 8)  # Monday (10 days, includes 2 weekends)
        
        multiplier = self.date_intel.adjust_urgency_for_weekends(due_date, current)
        
        # Should have some adjustment
        self.assertIsInstance(multiplier, float)
        self.assertGreaterEqual(multiplier, 0.8)
        self.assertLessEqual(multiplier, 1.2)


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and boundary conditions"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.analyzer = TaskAnalyzer()
        self.today = datetime.now().strftime('%Y-%m-%d')
    
    def test_empty_task_list(self):
        """Test analysis with empty task list"""
        result = self.analyzer.analyze_tasks([], SortingStrategy.SMART_BALANCE)
        
        self.assertEqual(len(result['tasks']), 0)
        self.assertEqual(result['total_tasks'], 0)
    
    def test_single_task(self):
        """Test analysis with single task"""
        tasks = [{
            "id": "solo",
            "title": "Solo Task",
            "due_date": self.today,
            "estimated_hours": 1,
            "importance": 5,
            "dependencies": []
        }]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        self.assertEqual(len(result['tasks']), 1)
    
    def test_self_dependency(self):
        """Test task depending on itself"""
        tasks = [{
            "id": "self",
            "title": "Self-dependent Task",
            "due_date": self.today,
            "estimated_hours": 1,
            "importance": 5,
            "dependencies": ["self"]  # Depends on itself
        }]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        # Should detect circular dependency
        circular_error = next(
            (e for e in result['errors'] if e.get('type') == 'circular_dependency'),
            None
        )
        self.assertIsNotNone(circular_error)
    
    def test_nonexistent_dependency(self):
        """Test dependency on non-existent task"""
        tasks = [{
            "id": "task1",
            "title": "Task",
            "due_date": self.today,
            "estimated_hours": 1,
            "importance": 5,
            "dependencies": ["nonexistent"]
        }]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        # Should still process (dependency just won't count)
        self.assertEqual(len(result['tasks']), 1)
    
    def test_very_long_dependency_chain(self):
        """Test long chain of dependencies"""
        tasks = []
        for i in range(10):
            tasks.append({
                "id": f"task{i}",
                "title": f"Task {i}",
                "due_date": self.today,
                "estimated_hours": 1,
                "importance": 5,
                "dependencies": [f"task{i-1}"] if i > 0 else []
            })
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.SMART_BALANCE)
        
        # task0 should have highest dependency score (blocks all others)
        task0 = next(t for t in result['tasks'] if t['id'] == 'task0')
        self.assertGreater(task0['score_breakdown']['blocking_count'], 0)
    
    def test_extreme_importance_values(self):
        """Test extreme importance values"""
        tasks = [
            {
                "id": "max",
                "title": "Max Importance",
                "due_date": self.today,
                "estimated_hours": 1,
                "importance": 10,
                "dependencies": []
            },
            {
                "id": "min",
                "title": "Min Importance",
                "due_date": self.today,
                "estimated_hours": 1,
                "importance": 1,
                "dependencies": []
            }
        ]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.HIGH_IMPACT)
        
        # Max importance should rank first
        self.assertEqual(result['tasks'][0]['id'], 'max')
    
    def test_extreme_effort_values(self):
        """Test extreme effort values"""
        tasks = [
            {
                "id": "quick",
                "title": "Very Quick",
                "due_date": self.today,
                "estimated_hours": 0.1,
                "importance": 5,
                "dependencies": []
            },
            {
                "id": "long",
                "title": "Very Long",
                "due_date": self.today,
                "estimated_hours": 100,
                "importance": 5,
                "dependencies": []
            }
        ]
        
        result = self.analyzer.analyze_tasks(tasks, SortingStrategy.FASTEST_WINS)
        
        # Quick task should rank first
        self.assertEqual(result['tasks'][0]['id'], 'quick')


def run_tests():
    """Run all tests and print results"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestTaskAnalyzer))
    suite.addTests(loader.loadTestsFromTestCase(TestDateIntelligence))
    suite.addTests(loader.loadTestsFromTestCase(TestEdgeCases))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("="*70)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
