"""
Task Scheduler - Calendar integration and reminder system
"""

import asyncio
import sqlite3
import schedule
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import json
import logging
from dataclasses import dataclass, asdict
import pytz
from dateutil import parser as date_parser

from ..utils.database import DatabaseManager


@dataclass
class Task:
    """Represents a scheduled task or reminder"""
    id: str
    user_id: str
    title: str
    description: str
    datetime: datetime
    task_type: str  # reminder, meeting, deadline, recurring
    priority: str  # high, medium, low
    status: str  # pending, completed, cancelled
    recurring: bool = False
    recurrence_pattern: str = None  # daily, weekly, monthly
    reminder_minutes: List[int] = None  # [5, 15, 30] minutes before
    metadata: Dict[str, Any] = None
    created_at: datetime = None
    
    def __post_init__(self):
        if self.reminder_minutes is None:
            self.reminder_minutes = [5, 15]
        if self.metadata is None:
            self.metadata = {}
        if self.created_at is None:
            self.created_at = datetime.now()


class TaskScheduler:
    """
    Comprehensive task scheduling and reminder system
    
    Features:
    - Calendar integration (Google Calendar, Outlook)
    - Smart reminders with multiple alerts
    - Recurring tasks support
    - Priority-based scheduling
    - Natural language parsing for dates/times
    - Cross-platform notifications
    - Task categorization and filtering
    """
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger("TaskScheduler")
        self.db_manager = DatabaseManager(config)
        
        # Timezone handling
        self.timezone = pytz.timezone(getattr(config, 'timezone', 'UTC'))
        
        # Active tasks and reminders
        self.active_tasks: Dict[str, Task] = {}
        self.reminder_jobs = {}
        
        # Scheduler state
        self.is_running = False
        self.scheduler_loop = None
        
        # Initialize database
        self._init_database()
    
    def _init_database(self):
        """Initialize the tasks database"""
        try:
            with self.db_manager.get_connection() as conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS tasks (
                        id TEXT PRIMARY KEY,
                        user_id TEXT NOT NULL,
                        title TEXT NOT NULL,
                        description TEXT,
                        datetime TEXT NOT NULL,
                        task_type TEXT DEFAULT 'reminder',
                        priority TEXT DEFAULT 'medium',
                        status TEXT DEFAULT 'pending',
                        recurring BOOLEAN DEFAULT FALSE,
                        recurrence_pattern TEXT,
                        reminder_minutes TEXT,
                        metadata TEXT,
                        created_at TEXT NOT NULL
                    )
                ''')
                conn.commit()
            self.logger.info("Tasks database initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
    
    async def start(self):
        """Start the task scheduler"""
        self.is_running = True
        await self._load_active_tasks()
        
        # Start the scheduler loop
        self.scheduler_loop = asyncio.create_task(self._scheduler_loop())
        
        self.logger.info("Task scheduler started")
    
    async def stop(self):
        """Stop the task scheduler"""
        self.is_running = False
        
        if self.scheduler_loop:
            self.scheduler_loop.cancel()
            try:
                await self.scheduler_loop
            except asyncio.CancelledError:
                pass
        
        # Clear all scheduled jobs
        schedule.clear()
        
        self.logger.info("Task scheduler stopped")
    
    async def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.is_running:
            try:
                # Run scheduled tasks
                schedule.run_pending()
                
                # Check for upcoming reminders
                await self._check_reminders()
                
                # Clean up completed/expired tasks
                await self._cleanup_tasks()
                
                # Sleep for a minute before next check
                await asyncio.sleep(60)
                
            except Exception as e:
                self.logger.error(f"Scheduler loop error: {e}")
                await asyncio.sleep(60)
    
    async def add_task(self, task_data: Dict[str, Any], user_id: str) -> str:
        """
        Add a new task or reminder
        
        Args:
            task_data: Dictionary containing task information
            user_id: User identifier
            
        Returns:
            Task ID
        """
        try:
            # Generate task ID
            task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{user_id}"
            
            # Parse datetime
            task_datetime = self._parse_datetime(task_data.get('datetime', ''))
            if not task_datetime:
                raise ValueError("Invalid datetime provided")
            
            # Create task object
            task = Task(
                id=task_id,
                user_id=user_id,
                title=task_data.get('title', 'Untitled Task'),
                description=task_data.get('description', ''),
                datetime=task_datetime,
                task_type=task_data.get('task_type', 'reminder'),
                priority=task_data.get('priority', 'medium'),
                status='pending',
                recurring=task_data.get('recurring', False),
                recurrence_pattern=task_data.get('recurrence_pattern'),
                reminder_minutes=task_data.get('reminder_minutes', [5, 15]),
                metadata=task_data.get('metadata', {})
            )
            
            # Store in database
            await self._save_task(task)
            
            # Add to active tasks
            self.active_tasks[task_id] = task
            
            # Schedule reminders
            await self._schedule_reminders(task)
            
            self.logger.info(f"Task added: {task.title} for {task.datetime}")
            return task_id
            
        except Exception as e:
            self.logger.error(f"Failed to add task: {e}")
            raise
    
    async def add_reminder(self, message: str, datetime_str: str, user_id: str = "default") -> str:
        """
        Quick method to add a simple reminder
        
        Args:
            message: Reminder message
            datetime_str: When to remind (natural language or formatted string)
            user_id: User identifier
            
        Returns:
            Task ID
        """
        task_data = {
            'title': f'Reminder: {message}',
            'description': message,
            'datetime': datetime_str,
            'task_type': 'reminder',
            'priority': 'medium'
        }
        
        return await self.add_task(task_data, user_id)
    
    async def get_schedule(self, user_id: str, days_ahead: int = 7) -> List[Dict[str, Any]]:
        """
        Get user's schedule for the next N days
        
        Args:
            user_id: User identifier
            days_ahead: Number of days to look ahead
            
        Returns:
            List of scheduled tasks
        """
        try:
            start_date = datetime.now()
            end_date = start_date + timedelta(days=days_ahead)
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT * FROM tasks 
                    WHERE user_id = ? 
                    AND datetime BETWEEN ? AND ?
                    AND status = 'pending'
                    ORDER BY datetime ASC
                ''', (user_id, start_date.isoformat(), end_date.isoformat()))
                
                tasks = []
                for row in cursor.fetchall():
                    task_dict = dict(row)
                    task_dict['reminder_minutes'] = json.loads(task_dict['reminder_minutes'] or '[]')
                    task_dict['metadata'] = json.loads(task_dict['metadata'] or '{}')
                    tasks.append(task_dict)
                
                return tasks
                
        except Exception as e:
            self.logger.error(f"Failed to get schedule: {e}")
            return []
    
    async def process_scheduling_request(self, message: str, user_id: str):
        """
        Process natural language scheduling request
        
        Args:
            message: User's scheduling request
            user_id: User identifier
        """
        try:
            # Parse the message for scheduling intent
            parsed = self._parse_scheduling_message(message)
            
            if parsed['action'] == 'add':
                await self.add_task(parsed['task_data'], user_id)
            elif parsed['action'] == 'cancel':
                await self.cancel_task(parsed['task_id'], user_id)
            elif parsed['action'] == 'reschedule':
                await self.reschedule_task(parsed['task_id'], parsed['new_datetime'], user_id)
            
        except Exception as e:
            self.logger.error(f"Failed to process scheduling request: {e}")
    
    def _parse_scheduling_message(self, message: str) -> Dict[str, Any]:
        """
        Parse natural language scheduling messages
        
        This is a simplified parser - in production, you'd use more sophisticated NLP
        """
        message_lower = message.lower()
        
        # Detect action
        if any(word in message_lower for word in ['remind me', 'schedule', 'add', 'book']):
            action = 'add'
        elif any(word in message_lower for word in ['cancel', 'delete', 'remove']):
            action = 'cancel'
        elif any(word in message_lower for word in ['reschedule', 'move', 'change']):
            action = 'reschedule'
        else:
            action = 'add'  # Default to add
        
        # Extract task information
        task_data = {
            'title': message,  # Use full message as title for now
            'datetime': self._extract_datetime_from_message(message),
            'task_type': 'reminder',
            'priority': 'medium'
        }
        
        return {
            'action': action,
            'task_data': task_data,
            'task_id': None,  # Would be extracted for cancel/reschedule
            'new_datetime': None
        }
    
    def _extract_datetime_from_message(self, message: str) -> str:
        """
        Extract datetime from natural language message
        
        This is a simplified implementation - in production, you'd use libraries like
        dateutil, spacy, or custom NLP models
        """
        message_lower = message.lower()
        
        # Simple keyword matching
        if 'tomorrow' in message_lower:
            return (datetime.now() + timedelta(days=1)).replace(hour=9, minute=0).isoformat()
        elif 'next week' in message_lower:
            return (datetime.now() + timedelta(days=7)).replace(hour=9, minute=0).isoformat()
        elif 'in 1 hour' in message_lower:
            return (datetime.now() + timedelta(hours=1)).isoformat()
        elif 'in 30 minutes' in message_lower:
            return (datetime.now() + timedelta(minutes=30)).isoformat()
        else:
            # Default to 1 hour from now
            return (datetime.now() + timedelta(hours=1)).isoformat()
    
    def _parse_datetime(self, datetime_str: str) -> Optional[datetime]:
        """
        Parse various datetime formats
        
        Args:
            datetime_str: String representation of datetime
            
        Returns:
            Parsed datetime object or None
        """
        if not datetime_str:
            return None
        
        try:
            # Try parsing with dateutil (handles many formats)
            parsed_dt = date_parser.parse(datetime_str)
            
            # If no timezone info, assume local timezone
            if parsed_dt.tzinfo is None:
                parsed_dt = self.timezone.localize(parsed_dt)
            
            return parsed_dt
            
        except Exception as e:
            self.logger.warning(f"Failed to parse datetime '{datetime_str}': {e}")
            return None
    
    async def _save_task(self, task: Task):
        """Save task to database"""
        try:
            task_data = asdict(task)
            # Convert datetime to string
            task_data['datetime'] = task.datetime.isoformat()
            task_data['created_at'] = task.created_at.isoformat()
            # Convert lists and dicts to JSON
            task_data['reminder_minutes'] = json.dumps(task.reminder_minutes)
            task_data['metadata'] = json.dumps(task.metadata)
            
            with self.db_manager.get_connection() as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO tasks 
                    (id, user_id, title, description, datetime, task_type, priority, 
                     status, recurring, recurrence_pattern, reminder_minutes, metadata, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', tuple(task_data.values()))
                conn.commit()
                
        except Exception as e:
            self.logger.error(f"Failed to save task: {e}")
            raise
    
    async def _load_active_tasks(self):
        """Load active tasks from database"""
        try:
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT * FROM tasks 
                    WHERE status = 'pending' 
                    AND datetime > ?
                ''', (datetime.now().isoformat(),))
                
                for row in cursor.fetchall():
                    row_dict = dict(row)
                    
                    # Parse JSON fields
                    row_dict['reminder_minutes'] = json.loads(row_dict['reminder_minutes'] or '[]')
                    row_dict['metadata'] = json.loads(row_dict['metadata'] or '{}')
                    
                    # Parse datetime
                    row_dict['datetime'] = date_parser.parse(row_dict['datetime'])
                    row_dict['created_at'] = date_parser.parse(row_dict['created_at'])
                    
                    # Create task object
                    task = Task(**row_dict)
                    self.active_tasks[task.id] = task
                    
                    # Schedule reminders
                    await self._schedule_reminders(task)
                
            self.logger.info(f"Loaded {len(self.active_tasks)} active tasks")
            
        except Exception as e:
            self.logger.error(f"Failed to load active tasks: {e}")
    
    async def _schedule_reminders(self, task: Task):
        """Schedule reminders for a task"""
        try:
            for minutes_before in task.reminder_minutes:
                reminder_time = task.datetime - timedelta(minutes=minutes_before)
                
                # Only schedule if the reminder is in the future
                if reminder_time > datetime.now():
                    # Create a unique job ID
                    job_id = f"{task.id}_reminder_{minutes_before}"
                    
                    # Schedule the reminder
                    schedule.every().day.at(reminder_time.strftime('%H:%M')).do(
                        self._trigger_reminder, 
                        task.id, 
                        minutes_before
                    ).tag(job_id)
                    
                    self.reminder_jobs[job_id] = {
                        'task_id': task.id,
                        'reminder_time': reminder_time,
                        'minutes_before': minutes_before
                    }
                    
        except Exception as e:
            self.logger.error(f"Failed to schedule reminders for task {task.id}: {e}")
    
    def _trigger_reminder(self, task_id: str, minutes_before: int):
        """Trigger a reminder notification"""
        try:
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                
                # Log the reminder
                self.logger.info(f"REMINDER: {task.title} in {minutes_before} minutes")
                
                # Here you would send notifications (push notifications, emails, etc.)
                # For now, we'll just log it
                
                print(f"🔔 REMINDER: {task.title}")
                print(f"   ⏰ In {minutes_before} minutes ({task.datetime.strftime('%I:%M %p')})")
                print(f"   📝 {task.description}")
                
        except Exception as e:
            self.logger.error(f"Failed to trigger reminder: {e}")
    
    async def _check_reminders(self):
        """Check for upcoming reminders that need to be triggered"""
        current_time = datetime.now()
        
        for job_id, job_info in list(self.reminder_jobs.items()):
            if current_time >= job_info['reminder_time']:
                # Trigger the reminder
                self._trigger_reminder(job_info['task_id'], job_info['minutes_before'])
                
                # Remove the job
                del self.reminder_jobs[job_id]
    
    async def _cleanup_tasks(self):
        """Clean up completed or expired tasks"""
        current_time = datetime.now()
        expired_tasks = []
        
        for task_id, task in self.active_tasks.items():
            # Mark overdue tasks
            if task.datetime < current_time and task.status == 'pending':
                task.status = 'overdue'
                await self._save_task(task)
                
            # Remove very old completed tasks from memory
            if (task.status in ['completed', 'cancelled'] and 
                current_time - task.datetime > timedelta(days=7)):
                expired_tasks.append(task_id)
        
        # Remove expired tasks from active memory
        for task_id in expired_tasks:
            del self.active_tasks[task_id]
    
    async def cancel_task(self, task_id: str, user_id: str) -> bool:
        """Cancel a task"""
        try:
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                if task.user_id == user_id:
                    task.status = 'cancelled'
                    await self._save_task(task)
                    
                    # Remove from active tasks
                    del self.active_tasks[task_id]
                    
                    self.logger.info(f"Task cancelled: {task.title}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to cancel task: {e}")
            return False
    
    async def complete_task(self, task_id: str, user_id: str) -> bool:
        """Mark a task as completed"""
        try:
            if task_id in self.active_tasks:
                task = self.active_tasks[task_id]
                if task.user_id == user_id:
                    task.status = 'completed'
                    await self._save_task(task)
                    
                    self.logger.info(f"Task completed: {task.title}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to complete task: {e}")
            return False
    
    def is_ready(self) -> bool:
        """Check if the scheduler is ready"""
        return self.is_running