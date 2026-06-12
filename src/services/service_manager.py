"""
Service Manager - External service integrations and automation
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass

from ..utils.database import DatabaseManager


@dataclass
class BookingRequest:
    """Represents a booking request"""
    id: str
    user_id: str
    service_type: str  # flight, hotel, restaurant, event
    request_details: Dict[str, Any]
    status: str  # pending, confirmed, cancelled, failed
    created_at: datetime
    metadata: Dict[str, Any] = None


class ServiceManager:
    """
    Manages external service integrations and automation
    
    Features:
    - Flight and hotel booking
    - Restaurant reservations
    - Event ticket booking
    - Email automation
    - Social media integration
    - Study assistance with academic resources
    - File management and organization
    """
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger("ServiceManager")
        self.db_manager = DatabaseManager(config)
        
        # Service status tracking
        self.active_requests: Dict[str, BookingRequest] = {}
        
        # Initialize database
        self._init_database()
    
    def _init_database(self):
        """Initialize the service requests database"""
        try:
            with self.db_manager.get_connection() as conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS service_requests (
                        id TEXT PRIMARY KEY,
                        user_id TEXT NOT NULL,
                        service_type TEXT NOT NULL,
                        request_details TEXT NOT NULL,
                        status TEXT DEFAULT 'pending',
                        created_at TEXT NOT NULL,
                        metadata TEXT
                    )
                ''')
                conn.commit()
            self.logger.info("Service requests database initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
    
    async def process_booking_request(self, message: str, user_id: str) -> Dict[str, Any]:
        """
        Process a booking request from natural language
        
        Args:
            message: User's booking request
            user_id: User identifier
            
        Returns:
            Booking status and information
        """
        try:
            # Parse the booking request
            parsed_request = self._parse_booking_request(message)
            
            if not parsed_request:
                return {
                    'status': 'failed',
                    'message': 'I couldn\'t understand your booking request. Can you provide more details?'
                }
            
            # Create booking request
            request_id = f"booking_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{user_id}"
            booking_request = BookingRequest(
                id=request_id,
                user_id=user_id,
                service_type=parsed_request['service_type'],
                request_details=parsed_request['details'],
                status='pending',
                created_at=datetime.now(),
                metadata={'original_message': message}
            )
            
            # Store request
            await self._save_booking_request(booking_request)
            self.active_requests[request_id] = booking_request
            
            # Process the booking based on type
            result = await self._process_specific_booking(booking_request)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Failed to process booking request: {e}")
            return {
                'status': 'failed',
                'message': f'Sorry, I encountered an error while processing your booking: {str(e)}'
            }
    
    def _parse_booking_request(self, message: str) -> Optional[Dict[str, Any]]:
        """Parse natural language booking request"""
        message_lower = message.lower()
        
        # Flight booking
        if any(word in message_lower for word in ['flight', 'plane', 'airline', 'fly']):
            return {
                'service_type': 'flight',
                'details': self._extract_flight_details(message)
            }
        
        # Hotel booking
        elif any(word in message_lower for word in ['hotel', 'room', 'accommodation', 'stay']):
            return {
                'service_type': 'hotel',
                'details': self._extract_hotel_details(message)
            }
        
        # Restaurant booking
        elif any(word in message_lower for word in ['restaurant', 'table', 'dinner', 'lunch', 'reservation']):
            return {
                'service_type': 'restaurant',
                'details': self._extract_restaurant_details(message)
            }
        
        # Event tickets
        elif any(word in message_lower for word in ['ticket', 'concert', 'show', 'movie', 'event']):
            return {
                'service_type': 'event',
                'details': self._extract_event_details(message)
            }
        
        return None
    
    def _extract_flight_details(self, message: str) -> Dict[str, Any]:
        """Extract flight booking details from message"""
        # This is a simplified parser - in production, you'd use more sophisticated NLP
        return {
            'from': 'TBD',  # Would extract from message
            'to': 'TBD',    # Would extract from message
            'date': 'TBD',  # Would extract from message
            'passengers': 1,
            'class': 'economy',
            'flexible_dates': False
        }
    
    def _extract_hotel_details(self, message: str) -> Dict[str, Any]:
        """Extract hotel booking details from message"""
        return {
            'location': 'TBD',
            'check_in': 'TBD',
            'check_out': 'TBD',
            'guests': 1,
            'rooms': 1,
            'preferences': []
        }
    
    def _extract_restaurant_details(self, message: str) -> Dict[str, Any]:
        """Extract restaurant booking details from message"""
        return {
            'restaurant': 'TBD',
            'date': 'TBD',
            'time': 'TBD',
            'party_size': 2,
            'preferences': []
        }
    
    def _extract_event_details(self, message: str) -> Dict[str, Any]:
        """Extract event booking details from message"""
        return {
            'event': 'TBD',
            'date': 'TBD',
            'location': 'TBD',
            'tickets': 1,
            'preferences': []
        }
    
    async def _process_specific_booking(self, request: BookingRequest) -> Dict[str, Any]:
        """Process specific booking based on type"""
        
        if request.service_type == 'flight':
            return await self._process_flight_booking(request)
        elif request.service_type == 'hotel':
            return await self._process_hotel_booking(request)
        elif request.service_type == 'restaurant':
            return await self._process_restaurant_booking(request)
        elif request.service_type == 'event':
            return await self._process_event_booking(request)
        else:
            return {
                'status': 'failed',
                'message': f'Booking type {request.service_type} not supported yet'
            }
    
    async def _process_flight_booking(self, request: BookingRequest) -> Dict[str, Any]:
        """Process flight booking - would integrate with flight APIs"""
        
        # Mock implementation - would integrate with actual flight booking APIs
        self.logger.info(f"Processing flight booking: {request.id}")
        
        # Simulate API call delay
        await asyncio.sleep(1)
        
        # Mock response
        return {
            'status': 'pending_confirmation',
            'message': 'I found some flight options for you! However, I need more specific details like departure city, destination, and dates to proceed with the actual booking.',
            'request_id': request.id,
            'next_steps': [
                'Please provide departure city',
                'Please provide destination city', 
                'Please provide travel dates',
                'I\'ll then search for the best flights and prices'
            ]
        }
    
    async def _process_hotel_booking(self, request: BookingRequest) -> Dict[str, Any]:
        """Process hotel booking - would integrate with hotel APIs"""
        
        self.logger.info(f"Processing hotel booking: {request.id}")
        
        await asyncio.sleep(1)
        
        return {
            'status': 'pending_confirmation',
            'message': 'I\'m ready to help you find the perfect hotel! I need a few more details to search for the best options.',
            'request_id': request.id,
            'next_steps': [
                'Which city or location?',
                'Check-in and check-out dates?',
                'Number of guests and rooms?',
                'Any specific preferences (budget, amenities, etc.)?'
            ]
        }
    
    async def _process_restaurant_booking(self, request: BookingRequest) -> Dict[str, Any]:
        """Process restaurant booking - would integrate with restaurant APIs"""
        
        self.logger.info(f"Processing restaurant booking: {request.id}")
        
        await asyncio.sleep(1)
        
        return {
            'status': 'pending_confirmation',
            'message': 'Let me help you make that restaurant reservation! I need some details to find and book the perfect spot.',
            'request_id': request.id,
            'next_steps': [
                'Which restaurant or type of cuisine?',
                'Preferred date and time?',
                'How many people?',
                'Any dietary restrictions or preferences?'
            ]
        }
    
    async def _process_event_booking(self, request: BookingRequest) -> Dict[str, Any]:
        """Process event ticket booking - would integrate with ticketing APIs"""
        
        self.logger.info(f"Processing event booking: {request.id}")
        
        await asyncio.sleep(1)
        
        return {
            'status': 'pending_confirmation',
            'message': 'Exciting! Let me help you get those tickets. I need some specifics to find the best seats.',
            'request_id': request.id,
            'next_steps': [
                'What event are you interested in?',
                'Preferred date (if multiple dates available)?',
                'How many tickets do you need?',
                'Any seating preferences or budget range?'
            ]
        }
    
    async def process_study_request(self, message: str, user_id: str) -> Dict[str, Any]:
        """
        Process study/research assistance request
        
        Args:
            message: User's study request
            user_id: User identifier
            
        Returns:
            Study assistance information
        """
        try:
            # Analyze the study request
            study_type = self._analyze_study_request(message)
            
            response = {
                'status': 'success',
                'study_type': study_type,
                'assistance_provided': []
            }
            
            if study_type == 'research':
                response['message'] = 'I can help you with research! Let me break this down into manageable steps.'
                response['assistance_provided'] = [
                    'Academic source recommendations',
                    'Research methodology guidance',
                    'Citation format assistance',
                    'Topic organization help'
                ]
            
            elif study_type == 'explanation':
                response['message'] = 'Great question! Let me explain this concept in a way that makes sense.'
                response['assistance_provided'] = [
                    'Concept breakdown',
                    'Real-world examples',
                    'Related topics',
                    'Practice suggestions'
                ]
            
            elif study_type == 'problem_solving':
                response['message'] = 'Let\'s work through this problem step by step!'
                response['assistance_provided'] = [
                    'Problem analysis',
                    'Solution strategy',
                    'Step-by-step walkthrough',
                    'Similar practice problems'
                ]
            
            else:
                response['message'] = 'I\'m here to help with your studies! What specific topic would you like to explore?'
                response['assistance_provided'] = [
                    'Topic explanation',
                    'Research assistance',
                    'Study planning',
                    'Resource recommendations'
                ]
            
            return response
            
        except Exception as e:
            self.logger.error(f"Failed to process study request: {e}")
            return {
                'status': 'failed',
                'message': 'Sorry, I had trouble understanding your study request. Can you be more specific?'
            }
    
    def _analyze_study_request(self, message: str) -> str:
        """Analyze what type of study assistance is needed"""
        message_lower = message.lower()
        
        if any(word in message_lower for word in ['research', 'paper', 'sources', 'references']):
            return 'research'
        elif any(word in message_lower for word in ['explain', 'what is', 'how does', 'why']):
            return 'explanation'  
        elif any(word in message_lower for word in ['solve', 'problem', 'calculate', 'find']):
            return 'problem_solving'
        elif any(word in message_lower for word in ['study plan', 'schedule', 'organize']):
            return 'planning'
        else:
            return 'general'
    
    async def send_email(self, to_email: str, subject: str, body: str, user_id: str) -> Dict[str, Any]:
        """
        Send email on behalf of user
        
        Args:
            to_email: Recipient email
            subject: Email subject
            body: Email body
            user_id: User identifier
            
        Returns:
            Email send status
        """
        try:
            # Mock email sending - would integrate with actual email service
            self.logger.info(f"Sending email to {to_email}: {subject}")
            
            # Simulate email sending delay
            await asyncio.sleep(1)
            
            return {
                'status': 'sent',
                'message': f'Email sent successfully to {to_email}!',
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
            return {
                'status': 'failed', 
                'message': f'Failed to send email: {str(e)}'
            }
    
    async def manage_calendar(self, action: str, event_data: Dict[str, Any], user_id: str) -> Dict[str, Any]:
        """
        Manage calendar events
        
        Args:
            action: add, update, delete, list
            event_data: Event information
            user_id: User identifier
            
        Returns:
            Calendar operation status
        """
        try:
            if action == 'add':
                return {
                    'status': 'success',
                    'message': 'Event added to your calendar!',
                    'event_id': f"event_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                }
            elif action == 'list':
                return {
                    'status': 'success',
                    'events': [
                        {
                            'title': 'Sample Meeting',
                            'date': '2023-12-01',
                            'time': '10:00 AM'
                        }
                    ]
                }
            else:
                return {
                    'status': 'success',
                    'message': f'Calendar {action} completed!'
                }
                
        except Exception as e:
            self.logger.error(f"Calendar operation failed: {e}")
            return {
                'status': 'failed',
                'message': f'Calendar operation failed: {str(e)}'
            }
    
    async def _save_booking_request(self, request: BookingRequest):
        """Save booking request to database"""
        try:
            import json
            
            with self.db_manager.get_connection() as conn:
                conn.execute('''
                    INSERT INTO service_requests 
                    (id, user_id, service_type, request_details, status, created_at, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    request.id,
                    request.user_id,
                    request.service_type,
                    json.dumps(request.request_details),
                    request.status,
                    request.created_at.isoformat(),
                    json.dumps(request.metadata or {})
                ))
                conn.commit()
                
        except Exception as e:
            self.logger.error(f"Failed to save booking request: {e}")
            raise
    
    async def get_booking_status(self, request_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a booking request"""
        try:
            if request_id in self.active_requests:
                request = self.active_requests[request_id]
                if request.user_id == user_id:
                    return {
                        'request_id': request.id,
                        'service_type': request.service_type,
                        'status': request.status,
                        'created_at': request.created_at.isoformat(),
                        'details': request.request_details
                    }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to get booking status: {e}")
            return None
    
    async def cancel_booking_request(self, request_id: str, user_id: str) -> bool:
        """Cancel a booking request"""
        try:
            if request_id in self.active_requests:
                request = self.active_requests[request_id]
                if request.user_id == user_id:
                    request.status = 'cancelled'
                    await self._save_booking_request(request)
                    
                    self.logger.info(f"Booking request cancelled: {request_id}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to cancel booking request: {e}")
            return False
    
    def is_ready(self) -> bool:
        """Check if service manager is ready"""
        return True