"""
Database Manager - SQLite database operations and management
"""

import sqlite3
import logging
import os
from contextlib import contextmanager
from typing import Any, Dict, Optional


class DatabaseManager:
    """
    Manages SQLite database connections and operations
    """
    
    def __init__(self, config, db_path: str = None):
        self.config = config
        self.logger = logging.getLogger("DatabaseManager")
        
        # Database path
        if db_path:
            self.db_path = db_path
        else:
            # Create data directory if it doesn't exist
            os.makedirs("data", exist_ok=True)
            self.db_path = os.path.join("data", "jarvis_assistant.db")
        
        # Initialize database
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize the database with basic tables"""
        try:
            with self.get_connection() as conn:
                # Enable foreign keys
                conn.execute("PRAGMA foreign_keys = ON")
                
                # Create users table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS users (
                        id TEXT PRIMARY KEY,
                        name TEXT,
                        email TEXT,
                        preferences TEXT,
                        created_at TEXT NOT NULL,
                        last_active TEXT
                    )
                ''')
                
                # Create conversations table
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS conversations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id TEXT NOT NULL,
                        role TEXT NOT NULL,
                        message TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        metadata TEXT,
                        FOREIGN KEY (user_id) REFERENCES users (id)
                    )
                ''')
                
                conn.commit()
                self.logger.info("Database initialized successfully")
                
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections
        
        Usage:
            with db_manager.get_connection() as conn:
                cursor = conn.execute("SELECT * FROM table")
        """
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Enable row access by column name
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            self.logger.error(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def execute_query(self, query: str, params: tuple = None) -> list:
        """
        Execute a SELECT query and return results
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            List of query results
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(query, params or ())
                return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}")
            return []
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """
        Execute an UPDATE/INSERT/DELETE query
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            Number of affected rows
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(query, params or ())
                conn.commit()
                return cursor.rowcount
        except Exception as e:
            self.logger.error(f"Update execution failed: {e}")
            return 0
    
    def backup_database(self, backup_path: str = None) -> bool:
        """
        Create a backup of the database
        
        Args:
            backup_path: Path for backup file
            
        Returns:
            Success status
        """
        try:
            if not backup_path:
                backup_path = f"{self.db_path}.backup"
            
            with self.get_connection() as source:
                with sqlite3.connect(backup_path) as backup:
                    source.backup(backup)
            
            self.logger.info(f"Database backed up to {backup_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Database backup failed: {e}")
            return False
    
    def get_table_info(self, table_name: str) -> list:
        """Get information about a table structure"""
        try:
            return self.execute_query(f"PRAGMA table_info({table_name})")
        except Exception as e:
            self.logger.error(f"Failed to get table info for {table_name}: {e}")
            return []
    
    def get_database_size(self) -> int:
        """Get database file size in bytes"""
        try:
            return os.path.getsize(self.db_path)
        except Exception as e:
            self.logger.error(f"Failed to get database size: {e}")
            return 0