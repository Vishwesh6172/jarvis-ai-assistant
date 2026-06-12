"""
Security Manager - Encryption, access control, and security utilities
"""

import hashlib
import secrets
import logging
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os


class SecurityManager:
    """
    Handles security, encryption, and access control
    
    Features:
    - Data encryption/decryption
    - Password hashing and verification
    - API key management
    - Access control
    - Secure storage
    """
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger("SecurityManager")
        
        # Initialize encryption key
        self._encryption_key = None
        self._setup_encryption()
    
    def _setup_encryption(self):
        """Setup encryption keys and ciphers"""
        try:
            # Try to load existing key
            key_file = "data/encryption.key"
            if os.path.exists(key_file):
                with open(key_file, 'rb') as f:
                    self._encryption_key = f.read()
            else:
                # Generate new key
                self._encryption_key = Fernet.generate_key()
                
                # Create data directory if it doesn't exist
                os.makedirs("data", exist_ok=True)
                
                # Save key securely
                with open(key_file, 'wb') as f:
                    f.write(self._encryption_key)
                
                # Set restrictive permissions (Unix-like systems)
                try:
                    os.chmod(key_file, 0o600)
                except AttributeError:
                    pass  # Windows doesn't have os.chmod
            
            self.logger.info("Encryption key loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to setup encryption: {e}")
            # Generate a session-only key as fallback
            self._encryption_key = Fernet.generate_key()
    
    def encrypt_data(self, data: str) -> str:
        """
        Encrypt sensitive data
        
        Args:
            data: Data to encrypt
            
        Returns:
            Encrypted data as base64 string
        """
        try:
            fernet = Fernet(self._encryption_key)
            encrypted_data = fernet.encrypt(data.encode())
            return base64.b64encode(encrypted_data).decode()
        except Exception as e:
            self.logger.error(f"Encryption failed: {e}")
            return data  # Return original data if encryption fails
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """
        Decrypt sensitive data
        
        Args:
            encrypted_data: Base64 encoded encrypted data
            
        Returns:
            Decrypted data as string
        """
        try:
            fernet = Fernet(self._encryption_key)
            decoded_data = base64.b64decode(encrypted_data.encode())
            decrypted_data = fernet.decrypt(decoded_data)
            return decrypted_data.decode()
        except Exception as e:
            self.logger.error(f"Decryption failed: {e}")
            return encrypted_data  # Return original data if decryption fails
    
    def hash_password(self, password: str) -> str:
        """
        Hash a password using SHA-256 with salt
        
        Args:
            password: Password to hash
            
        Returns:
            Hashed password with salt
        """
        try:
            # Generate a random salt
            salt = secrets.token_hex(16)
            
            # Hash password with salt
            password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
            
            # Return salt:hash format
            return f"{salt}:{password_hash}"
            
        except Exception as e:
            self.logger.error(f"Password hashing failed: {e}")
            return ""
    
    def verify_password(self, password: str, stored_hash: str) -> bool:
        """
        Verify a password against stored hash
        
        Args:
            password: Password to verify
            stored_hash: Stored hash in salt:hash format
            
        Returns:
            True if password matches
        """
        try:
            if ':' not in stored_hash:
                return False
            
            salt, hash_value = stored_hash.split(':', 1)
            
            # Hash the provided password with the stored salt
            password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
            
            # Compare hashes
            return password_hash == hash_value
            
        except Exception as e:
            self.logger.error(f"Password verification failed: {e}")
            return False
    
    def generate_api_key(self, length: int = 32) -> str:
        """
        Generate a secure API key
        
        Args:
            length: Length of the API key
            
        Returns:
            Generated API key
        """
        try:
            return secrets.token_urlsafe(length)
        except Exception as e:
            self.logger.error(f"API key generation failed: {e}")
            return secrets.token_hex(length)
    
    def validate_api_key(self, api_key: str, stored_keys: list) -> bool:
        """
        Validate an API key against stored keys
        
        Args:
            api_key: API key to validate
            stored_keys: List of valid API keys
            
        Returns:
            True if API key is valid
        """
        try:
            # Use secure string comparison to prevent timing attacks
            return any(secrets.compare_digest(api_key, stored_key) for stored_key in stored_keys)
        except Exception as e:
            self.logger.error(f"API key validation failed: {e}")
            return False
    
    def sanitize_input(self, user_input: str) -> str:
        """
        Sanitize user input to prevent injection attacks
        
        Args:
            user_input: Raw user input
            
        Returns:
            Sanitized input
        """
        try:
            # Remove potentially dangerous characters
            dangerous_chars = ['<', '>', '"', "'", '&', '\x00']
            sanitized = user_input
            
            for char in dangerous_chars:
                sanitized = sanitized.replace(char, '')
            
            # Limit length
            max_length = 1000
            if len(sanitized) > max_length:
                sanitized = sanitized[:max_length]
                self.logger.warning(f"Input truncated to {max_length} characters")
            
            return sanitized.strip()
            
        except Exception as e:
            self.logger.error(f"Input sanitization failed: {e}")
            return ""
    
    def generate_session_token(self) -> str:
        """
        Generate a secure session token
        
        Returns:
            Session token
        """
        try:
            return secrets.token_urlsafe(32)
        except Exception as e:
            self.logger.error(f"Session token generation failed: {e}")
            return secrets.token_hex(32)
    
    def create_secure_hash(self, data: str) -> str:
        """
        Create a secure hash of data
        
        Args:
            data: Data to hash
            
        Returns:
            SHA-256 hash of the data
        """
        try:
            return hashlib.sha256(data.encode()).hexdigest()
        except Exception as e:
            self.logger.error(f"Hash creation failed: {e}")
            return ""
    
    def mask_sensitive_data(self, data: str, mask_char: str = '*', show_last: int = 4) -> str:
        """
        Mask sensitive data for logging/display
        
        Args:
            data: Sensitive data to mask
            mask_char: Character to use for masking
            show_last: Number of characters to show at the end
            
        Returns:
            Masked data
        """
        try:
            if len(data) <= show_last:
                return mask_char * len(data)
            
            masked_length = len(data) - show_last
            return (mask_char * masked_length) + data[-show_last:]
            
        except Exception as e:
            self.logger.error(f"Data masking failed: {e}")
            return mask_char * 8
    
    def is_safe_file_path(self, file_path: str) -> bool:
        """
        Check if a file path is safe (no path traversal)
        
        Args:
            file_path: File path to check
            
        Returns:
            True if path is safe
        """
        try:
            # Normalize the path
            normalized_path = os.path.normpath(file_path)
            
            # Check for path traversal attempts
            if '..' in normalized_path:
                return False
            
            # Check for absolute paths (depending on requirements)
            if os.path.isabs(normalized_path):
                return False
            
            # Check for null bytes
            if '\x00' in file_path:
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"File path validation failed: {e}")
            return False
    
    def rate_limit_check(self, identifier: str, max_requests: int = 100, time_window: int = 3600) -> bool:
        """
        Simple rate limiting check
        
        Args:
            identifier: Unique identifier (IP, user ID, etc.)
            max_requests: Maximum requests allowed
            time_window: Time window in seconds
            
        Returns:
            True if request is allowed
        """
        try:
            # This is a simple implementation
            # In production, you'd use Redis or similar
            
            if not hasattr(self, '_rate_limit_cache'):
                self._rate_limit_cache = {}
            
            import time
            current_time = time.time()
            
            # Clean up old entries
            expired_keys = []
            for key, data in self._rate_limit_cache.items():
                if current_time - data['first_request'] > time_window:
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self._rate_limit_cache[key]
            
            # Check current identifier
            if identifier not in self._rate_limit_cache:
                self._rate_limit_cache[identifier] = {
                    'count': 1,
                    'first_request': current_time
                }
                return True
            
            data = self._rate_limit_cache[identifier]
            if current_time - data['first_request'] > time_window:
                # Reset window
                self._rate_limit_cache[identifier] = {
                    'count': 1,
                    'first_request': current_time
                }
                return True
            
            if data['count'] >= max_requests:
                return False
            
            data['count'] += 1
            return True
            
        except Exception as e:
            self.logger.error(f"Rate limit check failed: {e}")
            return True  # Allow request if check fails
    
    def get_security_headers(self) -> Dict[str, str]:
        """
        Get security headers for HTTP responses
        
        Returns:
            Dictionary of security headers
        """
        return {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'",
            'Referrer-Policy': 'strict-origin-when-cross-origin'
        }
    
    def audit_log(self, action: str, user_id: str, details: Dict[str, Any] = None):
        """
        Log security-relevant actions
        
        Args:
            action: Action being performed
            user_id: User performing the action
            details: Additional details about the action
        """
        try:
            audit_entry = {
                'timestamp': str(datetime.now()),
                'action': action,
                'user_id': user_id,
                'details': details or {}
            }
            
            # In production, this would go to a dedicated audit log
            self.logger.info(f"AUDIT: {audit_entry}")
            
        except Exception as e:
            self.logger.error(f"Audit logging failed: {e}")


# Import datetime for audit logging
from datetime import datetime