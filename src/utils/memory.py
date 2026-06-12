"""
Conversation Memory - Store and retrieve conversation history for personalized interactions
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from .database import DatabaseManager


class ConversationMemory:
    """
    Manages conversation history and user context for personalized interactions
    
    Features:
    - Conversation history storage
    - User preference learning
    - Context-aware responses
    - Long-term memory patterns
    """
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger("ConversationMemory")
        self.db_manager = DatabaseManager(config)
        
        # Memory settings
        self.max_short_term_messages = 50  # Keep last 50 messages in memory
        self.max_long_term_days = 365      # Keep messages for 1 year
        
        # In-memory cache for recent conversations
        self.recent_conversations: Dict[str, List[Dict]] = {}
        
        # User profiles and preferences
        self.user_profiles: Dict[str, Dict] = {}
        
        # Initialize memory tables
        self._initialize_memory_tables()
    
    def _initialize_memory_tables(self):
        """Initialize memory-related database tables"""
        try:
            with self.db_manager.get_connection() as conn:
                # Create user preferences table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS user_preferences (
                        user_id TEXT PRIMARY KEY,
                        preferences TEXT NOT NULL,
                        personality_adjustments TEXT,
                        learning_data TEXT,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                ''')
                
                # Create memory patterns table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS memory_patterns (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        pattern_type TEXT NOT NULL,
                        pattern_data TEXT NOT NULL,
                        frequency INTEGER DEFAULT 1,
                        last_seen TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                ''')
                
                conn.commit()
                self.logger.info("Memory tables initialized")
                
        except Exception as e:
            self.logger.error(f"Failed to initialize memory tables: {e}")
    
    async def store_message(self, user_id: str, role: str, message: str, metadata: Dict[str, Any] = None):
        """
        Store a conversation message
        
        Args:
            user_id: User identifier
            role: 'user' or 'assistant'
            message: The message content
            metadata: Additional message metadata
        """
        try:
            timestamp = datetime.now().isoformat()
            
            # Store in database
            with self.db_manager.get_connection() as conn:
                conn.execute('''
                    INSERT INTO conversations (user_id, role, message, timestamp, metadata)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    user_id,
                    role,
                    message,
                    timestamp,
                    json.dumps(metadata or {})
                ))
                conn.commit()
            
            # Update in-memory cache
            if user_id not in self.recent_conversations:
                self.recent_conversations[user_id] = []
            
            self.recent_conversations[user_id].append({
                'role': role,
                'message': message,
                'timestamp': timestamp,
                'metadata': metadata or {}
            })
            
            # Limit cache size
            if len(self.recent_conversations[user_id]) > self.max_short_term_messages:
                self.recent_conversations[user_id] = self.recent_conversations[user_id][-self.max_short_term_messages:]
            
            # Learn from the message
            await self._learn_from_message(user_id, role, message, metadata)
            
        except Exception as e:
            self.logger.error(f"Failed to store message: {e}")
    
    async def get_recent_messages(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent conversation messages
        
        Args:
            user_id: User identifier  
            limit: Maximum number of messages to return
            
        Returns:
            List of recent messages
        """
        try:
            # Check in-memory cache first
            if user_id in self.recent_conversations and self.recent_conversations[user_id]:
                return self.recent_conversations[user_id][-limit:]
            
            # Query database
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT role, message, timestamp, metadata
                    FROM conversations
                    WHERE user_id = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (user_id, limit))
                
                messages = []
                for row in cursor.fetchall():
                    messages.append({
                        'role': row['role'],
                        'message': row['message'],
                        'timestamp': row['timestamp'],
                        'metadata': json.loads(row['metadata'] or '{}')
                    })
                
                # Reverse to get chronological order
                messages.reverse()
                
                # Update cache
                self.recent_conversations[user_id] = messages
                
                return messages
                
        except Exception as e:
            self.logger.error(f"Failed to get recent messages: {e}")
            return []
    
    async def get_conversation_context(self, user_id: str, keywords: List[str] = None, days_back: int = 7) -> List[Dict[str, Any]]:
        """
        Get relevant conversation context based on keywords or time range
        
        Args:
            user_id: User identifier
            keywords: Keywords to search for
            days_back: Number of days to look back
            
        Returns:
            List of relevant messages
        """
        try:
            since_date = (datetime.now() - timedelta(days=days_back)).isoformat()
            
            if keywords:
                # Search for messages containing keywords
                keyword_conditions = ' OR '.join(['message LIKE ?'] * len(keywords))
                query = f'''
                    SELECT role, message, timestamp, metadata
                    FROM conversations
                    WHERE user_id = ? AND timestamp >= ? AND ({keyword_conditions})
                    ORDER BY timestamp DESC
                    LIMIT 20
                '''
                
                keyword_params = [f'%{keyword}%' for keyword in keywords]
                params = [user_id, since_date] + keyword_params
            else:
                # Get recent messages within time range
                query = '''
                    SELECT role, message, timestamp, metadata
                    FROM conversations
                    WHERE user_id = ? AND timestamp >= ?
                    ORDER BY timestamp DESC
                    LIMIT 20
                '''
                params = [user_id, since_date]
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute(query, params)
                
                messages = []
                for row in cursor.fetchall():
                    messages.append({
                        'role': row['role'],
                        'message': row['message'],
                        'timestamp': row['timestamp'],
                        'metadata': json.loads(row['metadata'] or '{}')
                    })
                
                return messages
                
        except Exception as e:
            self.logger.error(f"Failed to get conversation context: {e}")
            return []
    
    async def store_preferences(self, user_id: str, preferences: Dict[str, Any]):
        """
        Store user preferences
        
        Args:
            user_id: User identifier
            preferences: User preferences dictionary
        """
        try:
            timestamp = datetime.now().isoformat()
            
            with self.db_manager.get_connection() as conn:
                conn.execute('''
                    INSERT OR REPLACE INTO user_preferences 
                    (user_id, preferences, created_at, updated_at)
                    VALUES (?, ?, ?, ?)
                ''', (
                    user_id,
                    json.dumps(preferences),
                    timestamp,
                    timestamp
                ))
                conn.commit()
            
            # Update in-memory cache
            if user_id not in self.user_profiles:
                self.user_profiles[user_id] = {}
            
            self.user_profiles[user_id]['preferences'] = preferences
            self.user_profiles[user_id]['updated_at'] = timestamp
            
        except Exception as e:
            self.logger.error(f"Failed to store preferences: {e}")
    
    async def get_user_preferences(self, user_id: str) -> Dict[str, Any]:
        """
        Get user preferences
        
        Args:
            user_id: User identifier
            
        Returns:
            User preferences dictionary
        """
        try:
            # Check in-memory cache first
            if user_id in self.user_profiles and 'preferences' in self.user_profiles[user_id]:
                return self.user_profiles[user_id]['preferences']
            
            # Query database
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute('''
                    SELECT preferences, personality_adjustments, learning_data
                    FROM user_preferences
                    WHERE user_id = ?
                ''', (user_id,))
                
                row = cursor.fetchone()
                if row:
                    preferences = json.loads(row['preferences'])
                    
                    # Update cache
                    if user_id not in self.user_profiles:
                        self.user_profiles[user_id] = {}
                    self.user_profiles[user_id]['preferences'] = preferences
                    
                    return preferences
            
            return {}
            
        except Exception as e:
            self.logger.error(f"Failed to get user preferences: {e}")
            return {}
    
    async def _learn_from_message(self, user_id: str, role: str, message: str, metadata: Dict[str, Any] = None):
        """
        Learn patterns and preferences from messages
        
        Args:
            user_id: User identifier
            role: Message role
            message: Message content
            metadata: Message metadata
        """
        try:
            # Learn from user messages
            if role == 'user':
                # Extract patterns

                                # Extract personal facts
                current_prefs = await self.get_user_preferences(user_id)
                message_lower = message.lower()

                if "my dog's name is " in message_lower:
                    dog_name = message.split("is", 1)[1].strip()
                    current_prefs["dog_name"] = dog_name
                    await self.store_preferences(user_id, current_prefs)

                elif "my favorite color is " in message_lower:
                    color = message.split("is", 1)[1].strip()
                    current_prefs["favorite_color"] = color
                    await self.store_preferences(user_id, current_prefs)

                elif "my favourite color is " in message_lower:
                    color = message.split("is", 1)[1].strip()
                    current_prefs["favorite_color"] = color
                    await self.store_preferences(user_id, current_prefs)

                    
                patterns = self._extract_patterns(message)
                
                for pattern in patterns:
                    await self._update_memory_pattern(user_id, pattern['type'], pattern['data'])
                
                # Learn preferences from feedback
                if metadata:
                    sentiment = metadata.get('sentiment')
                    if sentiment:
                        await self._update_preference_learning(user_id, 'sentiment', sentiment, message)
            
        except Exception as e:
            self.logger.error(f"Failed to learn from message: {e}")
    
    def _extract_patterns(self, message: str) -> List[Dict[str, Any]]:
        """Extract patterns from user messages"""
        patterns = []
        message_lower = message.lower()
        
        # Time patterns
        if any(word in message_lower for word in ['morning', 'afternoon', 'evening', 'night']):
            current_hour = datetime.now().hour
            if 5 <= current_hour < 12:
                time_period = 'morning'
            elif 12 <= current_hour < 17:
                time_period = 'afternoon'
            elif 17 <= current_hour < 22:
                time_period = 'evening'
            else:
                time_period = 'night'
            
            patterns.append({
                'type': 'time_preference',
                'data': {'period': time_period, 'message_type': 'greeting'}
            })
        
        # Task patterns
        if any(word in message_lower for word in ['remind', 'schedule', 'book', 'find']):
            task_type = 'reminder' if 'remind' in message_lower else 'task'
            patterns.append({
                'type': 'task_preference',
                'data': {'task_type': task_type}
            })
        
        # Communication style patterns
        if any(word in message_lower for word in ['please', 'thank you', 'thanks']):
            patterns.append({
                'type': 'communication_style',
                'data': {'style': 'polite'}
            })
        elif any(word in message_lower for word in ['asap', 'quickly', 'urgent', 'now']):
            patterns.append({
                'type': 'communication_style',
                'data': {'style': 'urgent'}
            })
        
        return patterns
    
    async def _update_memory_pattern(self, user_id: str, pattern_type: str, pattern_data: Dict[str, Any]):
        """Update or create a memory pattern"""
        try:
            pattern_data_json = json.dumps(pattern_data)
            timestamp = datetime.now().isoformat()
            
            with self.db_manager.get_connection() as conn:
                # Check if pattern exists
                cursor = conn.execute('''
                    SELECT id, frequency FROM memory_patterns
                    WHERE user_id = ? AND pattern_type = ? AND pattern_data = ?
                ''', (user_id, pattern_type, pattern_data_json))
                
                existing = cursor.fetchone()
                
                if existing:
                    # Update frequency
                    conn.execute('''
                        UPDATE memory_patterns
                        SET frequency = frequency + 1, last_seen = ?
                        WHERE id = ?
                    ''', (timestamp, existing['id']))
                else:
                    # Create new pattern
                    conn.execute('''
                        INSERT INTO memory_patterns 
                        (user_id, pattern_type, pattern_data, frequency, last_seen, created_at)
                        VALUES (?, ?, ?, 1, ?, ?)
                    ''', (user_id, pattern_type, pattern_data_json, timestamp, timestamp))
                
                conn.commit()
                
        except Exception as e:
            self.logger.error(f"Failed to update memory pattern: {e}")
    
    async def _update_preference_learning(self, user_id: str, preference_type: str, value: Any, context: str):
        """Update learned preferences"""
        try:
            current_prefs = await self.get_user_preferences(user_id)
            
            if 'learned' not in current_prefs:
                current_prefs['learned'] = {}
            
            if preference_type not in current_prefs['learned']:
                current_prefs['learned'][preference_type] = {'values': [], 'contexts': []}
            
            # Add new learning data
            current_prefs['learned'][preference_type]['values'].append(value)
            current_prefs['learned'][preference_type]['contexts'].append(context[:100])  # Limit context length
            
            # Keep only recent learning data (last 10 entries)
            if len(current_prefs['learned'][preference_type]['values']) > 10:
                current_prefs['learned'][preference_type]['values'] = current_prefs['learned'][preference_type]['values'][-10:]
                current_prefs['learned'][preference_type]['contexts'] = current_prefs['learned'][preference_type]['contexts'][-10:]
            
            await self.store_preferences(user_id, current_prefs)
            
        except Exception as e:
            self.logger.error(f"Failed to update preference learning: {e}")
    
    async def get_user_patterns(self, user_id: str, pattern_type: str = None) -> List[Dict[str, Any]]:
        """
        Get learned user patterns
        
        Args:
            user_id: User identifier
            pattern_type: Specific pattern type to filter by
            
        Returns:
            List of user patterns
        """
        try:
            query = '''
                SELECT pattern_type, pattern_data, frequency, last_seen
                FROM memory_patterns
                WHERE user_id = ?
            '''
            params = [user_id]
            
            if pattern_type:
                query += ' AND pattern_type = ?'
                params.append(pattern_type)
            
            query += ' ORDER BY frequency DESC, last_seen DESC'
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute(query, params)
                
                patterns = []
                for row in cursor.fetchall():
                    patterns.append({
                        'type': row['pattern_type'],
                        'data': json.loads(row['pattern_data']),
                        'frequency': row['frequency'],
                        'last_seen': row['last_seen']
                    })
                
                return patterns
                
        except Exception as e:
            self.logger.error(f"Failed to get user patterns: {e}")
            return []
    
    async def cleanup_old_conversations(self, days_to_keep: int = None):
        """
        Clean up old conversation data
        
        Args:
            days_to_keep: Number of days of conversations to keep
        """
        try:
            days = days_to_keep or self.max_long_term_days
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            with self.db_manager.get_connection() as conn:
                cursor = conn.execute('''
                    DELETE FROM conversations
                    WHERE timestamp < ?
                ''', (cutoff_date,))
                
                deleted_count = cursor.rowcount
                conn.commit()
                
                self.logger.info(f"Cleaned up {deleted_count} old conversation messages")
                
        except Exception as e:
            self.logger.error(f"Failed to cleanup old conversations: {e}")
    
    async def get_memory_stats(self, user_id: str = None) -> Dict[str, Any]:
        """
        Get memory system statistics
        
        Args:
            user_id: Specific user to get stats for, or None for all users
            
        Returns:
            Memory statistics
        """
        try:
            stats = {}
            
            with self.db_manager.get_connection() as conn:
                if user_id:
                    # User-specific stats
                    cursor = conn.execute('''
                        SELECT COUNT(*) as message_count
                        FROM conversations
                        WHERE user_id = ?
                    ''', (user_id,))
                    stats['message_count'] = cursor.fetchone()['message_count']
                    
                    cursor = conn.execute('''
                        SELECT COUNT(*) as pattern_count
                        FROM memory_patterns
                        WHERE user_id = ?
                    ''', (user_id,))
                    stats['learned_patterns'] = cursor.fetchone()['pattern_count']
                    
                else:
                    # Global stats
                    cursor = conn.execute('SELECT COUNT(*) as total_messages FROM conversations')
                    stats['total_messages'] = cursor.fetchone()['total_messages']
                    
                    cursor = conn.execute('SELECT COUNT(DISTINCT user_id) as total_users FROM conversations')
                    stats['total_users'] = cursor.fetchone()['total_users']
                    
                    cursor = conn.execute('SELECT COUNT(*) as total_patterns FROM memory_patterns')
                    stats['total_patterns'] = cursor.fetchone()['total_patterns']
                
                # Cache stats
                stats['cached_users'] = len(self.recent_conversations)
                stats['cached_messages'] = sum(len(messages) for messages in self.recent_conversations.values())
                
                return stats
                
        except Exception as e:
            self.logger.error(f"Failed to get memory stats: {e}")
            return {}