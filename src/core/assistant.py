"""
Core AI Assistant - The main Jarvis AI class
"""

import asyncio
from email import message
import logging
from multiprocessing import context
import os
import yaml
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime

from ..personality.personality_engine import PersonalityEngine
from ..web.internet_connector import InternetConnector
from ..scheduler.task_scheduler import TaskScheduler
from ..services.service_manager import ServiceManager
from ..utils.memory import ConversationMemory
from ..utils.security import SecurityManager


@dataclass
class AssistantConfig:
    """Configuration for the AI Assistant"""
    name: str = "Jarvis"
    personality: str = "helpful_sarcastic"
    voice_enabled: bool = True
    learning_enabled: bool = True
    memory_enabled: bool = True
    ai_model: str = "gpt-4"
    temperature: float = 0.7
    max_tokens: int = 2000


class JarvisAssistant:
    """
    The main AI Assistant class - Your personal butler and PA
    
    Features:
    - Internet connectivity with real-time information access
    - Personality-driven responses (helpful, sarcastic, humorous, supportive)
    - Scheduling and reminder system
    - Learning and memory capabilities
    - Service integrations (booking, email, etc.)
    - Voice interaction
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.logger = self._setup_logging()
        
        # Initialize core components
        self.personality_engine = PersonalityEngine(self.config)
        self.internet_connector = InternetConnector(self.config)
        self.task_scheduler = TaskScheduler(self.config)
        self.service_manager = ServiceManager(self.config)
        self.memory = ConversationMemory(self.config) if self.config.memory_enabled else None
        self.security = SecurityManager(self.config)
        
        # State management
        self.is_active = False
        self.current_context = {}
        self.user_preferences = {}
        self.active_quizzes = {}
        
        self.logger.info(f"{self.config.name} AI Assistant initialized successfully")
    
    def _load_config(self, config_path: Optional[str]) -> AssistantConfig:
        """Load configuration from YAML file or use defaults"""
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config_data = yaml.safe_load(f)
                return AssistantConfig(**config_data.get('assistant', {}))
        return AssistantConfig()
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger(f"{self.config.name}Assistant")
        logger.setLevel(logging.INFO)
        
        # Create logs directory if it doesn't exist
        os.makedirs("logs", exist_ok=True)
        
        # File handler
        file_handler = logging.FileHandler("logs/jarvis.log")
        file_handler.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    async def start(self):
        """Start the AI Assistant"""
        self.is_active = True
        self.logger.info(f"{self.config.name} is now active and ready to assist!")
        
        # Start background services
        await self.task_scheduler.start()
        await self.internet_connector.start_monitoring()
        
        # Greeting message
        greeting = await self.personality_engine.generate_greeting()
        print(f"\n🤖 {greeting}")
        
        return greeting
    
    async def stop(self):
        """Stop the AI Assistant"""
        self.is_active = False
        await self.task_scheduler.stop()
        await self.internet_connector.stop_monitoring()
        self.logger.info(f"{self.config.name} is shutting down. See you later!")
    
    async def process_message(self, message: str, user_id: str = "default") -> str:
        """
        Process a message from the user and generate a response
        
        Args:
            message: The user's input message
            user_id: Unique identifier for the user
            
        Returns:
            The assistant's response
        """
        try:
            # Store conversation in memory
            if self.memory:
                await self.memory.store_message(user_id, "user", message)

                            # Active Quiz Answer Checking
            if user_id in self.active_quizzes:

                answer = message.strip().upper()

                if answer in ["A", "B", "C", "D"]:

                    quiz = self.active_quizzes[user_id]

                    correct = quiz["answer"]
                    explanation = quiz["explanation"]

                    del self.active_quizzes[user_id]

                    if answer == correct:
                        return f"✅ Correct!\n\n{explanation}"

                    return (
                        f"❌ Incorrect.\n\n"
                        f"Correct Answer: {correct}\n\n"
                        f"{explanation}"
                    )

            # Study Quiz Command
            if message.lower().startswith("quiz me on "):

                   topic = message[11:].strip()

                   import requests

                   quiz_prompt = f"""
Generate exactly ONE multiple-choice question about {topic}.

Rules:
- Provide one question.
- Provide four options A, B, C, D.
- Provide the correct answer.
- Provide a short but detailed explanation.

Format exactly:

Question:
...

A) ...
B) ...
C) ...
D) ...

Correct Answer: A

Explanation:
...
"""

                   
                   response = requests.post(
                       "http://localhost:11434/api/generate",
                       json={
                           "model": "qwen3:8b",
                           "prompt": quiz_prompt,
                           "stream": False
                       },
                       timeout=120
                  )
                   
                   if response.status_code == 200:

                       quiz_text = response.json()["response"].strip()


                       import re

                       answer_match = re.search(
                           r"Correct Answer:\s*([ABCD])",
                           quiz_text
                       )

                       explanation_match = re.search(
                           r"Explanation:\s*(.*)",
                           quiz_text,
                           re.DOTALL
                       )

                       if answer_match:

                           answer = answer_match.group(1)

                           explanation = ""

                           if explanation_match:
                               explanation = explanation_match.group(1).strip()

                           self.active_quizzes[user_id] = {
                               "answer": answer,
                               "explanation": explanation,
                               "topic": topic
                           }


                           visible_quiz = re.sub(
                               r"Correct Answer:.*",
                               "",
                               quiz_text,
                               flags=re.DOTALL
                           ).strip()

                           return (
                               visible_quiz
                               + "\n\nReply with A, B, C, or D."
                           )

                       return quiz_text

                   return "Failed to generate quiz."

            if message.lower().startswith("remember "):
                   if self.memory:

                      content = message[9:].strip()

                      if "=" in content:
                         key, value = content.split("=", 1)

                         prefs = await self.memory.get_user_preferences(user_id)

                         prefs[key.strip()] = value.strip()

                         await self.memory.store_preferences(user_id, prefs)

                         return f"I'll remember that: {key.strip()} = {value.strip()}"

                      return "Use: remember key = value"


            if message.lower().startswith("forget "):
                    if self.memory:

                       key = message[7:].strip()

                       prefs = await self.memory.get_user_preferences(user_id)

                       if key in prefs:
                          del prefs[key]

                          await self.memory.store_preferences(user_id, prefs)

                          return f"Forgot {key}"

                       return f"I don't have a memory called '{key}'"

            if message.lower().strip() == "show memories":
                   if self.memory:
                     prefs = await self.memory.get_user_preferences(user_id)

                     if prefs:
                        memory_text = "Stored Memories\n\n"

                        for key, value in prefs.items():
                            pretty_key = key.replace("_", " ").title()
                            memory_text += f"• {pretty_key}: {value}\n"

                        return memory_text

                     else:
                        return "I don't have any stored memories yet."

                   return "Memory system unavailable."

                            # Memory commands
            
            # Analyze the message intent
            intent = await self._analyze_intent(message)
            
            # Get contextual information if needed
            context = await self._gather_context(intent, message)
            
            # Generate response based on intent and personality
            response = await self._generate_response(message, intent, context, user_id)
            
            # Execute any actions if required
            if intent.get("requires_action"):
                await self._execute_action(intent, message, user_id)
            
            # Store assistant response in memory
            if self.memory:
                await self.memory.store_message(user_id, "assistant", response)
            
            return response
            
        except Exception as e:
            self.logger.error(f"Error processing message: {e}")
            return await self.personality_engine.generate_error_response(str(e))
    
    async def _analyze_intent(self, message: str) -> Dict[str, Any]:
        """Analyze the user's message to determine intent"""
        # This would integrate with NLP models to understand intent
        # For now, we'll use keyword matching
        
        message_lower = message.lower()
        intent = {
            "type": "general",
            "requires_action": False,
            "confidence": 0.5,
            "entities": []
        }
        
        # Check for specific intents
        if any(word in message_lower for word in ["schedule", "remind", "calendar", "appointment"]):
            intent["type"] = "scheduling"
            intent["requires_action"] = True
        elif any(word in message_lower for word in ["news", "latest", "update", "happening"]):
            intent["type"] = "news_query"
            intent["requires_action"] = True
        elif any(word in message_lower for word in ["book", "reserve", "ticket", "flight", "hotel"]):
            intent["type"] = "booking"
            intent["requires_action"] = True
        elif any(word in message_lower for word in ["study", "research", "learn", "explain"]):
            intent["type"] = "study_help"
            intent["requires_action"] = True
        elif any(word in message_lower for word in ["weather", "temperature", "forecast"]):
            intent["type"] = "weather"
            intent["requires_action"] = True
        
        return intent
    
    async def _gather_context(self, intent: Dict[str, Any], message: str) -> Dict[str, Any]:
        """Gather additional context based on the intent"""
        context = {"timestamp": datetime.now().isoformat()}
        
        if intent["type"] == "news_query":
            context["latest_news"] = await self.internet_connector.get_latest_news()
        elif intent["type"] == "weather":
            context["weather_data"] = await self.internet_connector.get_weather()
        elif intent["type"] == "study_help":
            context["research_data"] = await self.internet_connector.search_academic(message)
        
        return context
    
    async def _generate_response(self, message: str, intent: Dict[str, Any], 
                                context: Dict[str, Any], user_id: str) -> str:
        """Generate a response using the personality engine"""
        
        # Get conversation history for context
        history = []
        preferences = {}

        if self.memory:
          history = await self.memory.get_recent_messages(user_id, limit=10)
          preferences = await self.memory.get_user_preferences(user_id)

        context["user_preferences"] = preferences

        return await self.personality_engine.generate_response(
         message=message,
         intent=intent,
         context=context,
         history=history
        )
        
    
    async def _execute_action(self, intent: Dict[str, Any], message: str, user_id: str):
        """Execute actions based on the intent"""
        
        if intent["type"] == "scheduling":
            await self.task_scheduler.process_scheduling_request(message, user_id)
        elif intent["type"] == "booking":
            await self.service_manager.process_booking_request(message, user_id)
        elif intent["type"] == "news_query":
            # News data already fetched in context gathering
            pass
        elif intent["type"] == "study_help":
            await self.service_manager.process_study_request(message, user_id)
    
    async def add_reminder(self, message: str, datetime_str: str, user_id: str = "default"):
        """Add a reminder for the user"""
        return await self.task_scheduler.add_reminder(message, datetime_str, user_id)
    
    async def get_schedule(self, user_id: str = "default") -> List[Dict]:
        """Get the user's schedule"""
        return await self.task_scheduler.get_schedule(user_id)
    
    async def search_internet(self, query: str) -> str:
        """Search the internet for information"""
        results = await self.internet_connector.search(query)
        return await self.personality_engine.format_search_results(results)
    
    async def get_personality_stats(self) -> Dict[str, Any]:
        """Get current personality configuration and stats"""
        return await self.personality_engine.get_stats()
    
    async def update_user_preferences(self, user_id: str, preferences: Dict[str, Any]):
        """Update user preferences"""
        self.user_preferences[user_id] = preferences
        if self.memory:
            await self.memory.store_preferences(user_id, preferences)
    
    def get_status(self) -> Dict[str, Any]:
        """Get current assistant status"""
        return {
            "name": self.config.name,
            "active": self.is_active,
            "personality": self.config.personality,
            "voice_enabled": self.config.voice_enabled,
            "learning_enabled": self.config.learning_enabled,
            "memory_enabled": self.config.memory_enabled,
            "uptime": datetime.now().isoformat(),
            "components": {
                "personality_engine": self.personality_engine.is_ready(),
                "internet_connector": self.internet_connector.is_ready(),
                "task_scheduler": self.task_scheduler.is_ready(),
                "service_manager": self.service_manager.is_ready()
            }
        }