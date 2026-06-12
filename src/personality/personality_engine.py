"""
Personality Engine - Human-like interactions with humor, sarcasm, and support
"""

import random
import requests
from datetime import datetime
from typing import Dict, List, Any, Optional
import openai
import logging
from enum import Enum


class PersonalityTrait(Enum):
    HELPFUL = "helpful"
    SARCASTIC = "sarcastic"
    HUMOROUS = "humorous"
    SUPPORTIVE = "supportive"
    INTELLIGENT = "intelligent"
    PROACTIVE = "proactive"


class ResponseStyle(Enum):
    CASUAL = "casual"
    PROFESSIONAL = "professional"
    SARCASTIC = "sarcastic"
    SUPPORTIVE = "supportive"
    HUMOROUS = "humorous"


class PersonalityEngine:
    """
    Advanced personality system that makes Jarvis feel human-like
    
    Features:
    - Multiple personality traits (helpful, sarcastic, humorous, supportive)
    - Context-aware responses
    - Emotional intelligence
    - Adaptive personality based on user mood
    - Memory of past interactions for personalized responses
    - Learning from user preferences
    """
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger("PersonalityEngine")
        
        # Personality configuration
        self.traits = {
            PersonalityTrait.HELPFUL: 0.9,
            PersonalityTrait.SARCASTIC: 0.6,
            PersonalityTrait.HUMOROUS: 0.7,
            PersonalityTrait.SUPPORTIVE: 0.8,
            PersonalityTrait.INTELLIGENT: 0.9,
            PersonalityTrait.PROACTIVE: 0.7
        }
        
        # Response style weights
        self.response_styles = {
            ResponseStyle.CASUAL: 0.3,
            ResponseStyle.PROFESSIONAL: 0.4,
            ResponseStyle.SARCASTIC: 0.2,
            ResponseStyle.SUPPORTIVE: 0.1
        }
        
        # Mood and context tracking
        self.current_mood = "neutral"  # neutral, happy, concerned, frustrated
        self.interaction_count = 0
        self.user_preferences = {}
        
        # Pre-defined responses for common scenarios
        self._initialize_response_templates()
        
        # OpenAI client setup
        self.openai_client = None
        self._setup_ai_client()
    
    def _setup_ai_client(self):
        """Setup OpenAI client for advanced responses"""
        try:
            import os
            openai.api_key = os.getenv("OPENAI_API_KEY")
            if openai.api_key:
                self.openai_client = openai
                self.logger.info("OpenAI client initialized")
        except Exception as e:
            self.logger.warning(f"Could not initialize OpenAI client: {e}")
    
    def _initialize_response_templates(self):
        """Initialize pre-defined response templates"""
        self.greetings = {
            "morning": [
                "Good morning! Ready to conquer the day together?",
                "Morning! Hope you had your coffee because we've got work to do.",
                "Rise and shine! What's on the agenda today?",
                "Good morning! I've been busy while you were sleeping - check out the latest news when you're ready.",
                "*yawns digitally* Morning already? Alright, let's make today productive!"
            ],
            "afternoon": [
                "Good afternoon! How's your day treating you?",
                "Afternoon! Hope you're not thinking about that afternoon nap yet.",
                "Hey there! Halfway through the day - feeling accomplished or overwhelmed?",
                "Good afternoon! Perfect time for a quick productivity boost, don't you think?"
            ],
            "evening": [
                "Good evening! Winding down or still going strong?",
                "Evening! Time to relax or do we have more adventures ahead?",
                "Hey! How was your day? Ready for some evening planning?",
                "Good evening! Let's see what tomorrow has in store for us."
            ],
            "general": [
                "Well, well, well... look who's back! What can I do for you?",
                "Hello again! Ready for some digital magic?",
                "Hey there! Your friendly neighborhood AI at your service.",
                "Greetings, human! What fascinating task shall we tackle today?",
                "Oh, it's you! *dramatically* How can I assist you today?"
            ]
        }
        
        self.sarcastic_responses = [
            "Oh, absolutely! Because that's definitely how the internet works... 🙄",
            "Sure, let me just magically fix that for you with my infinite wisdom.",
            "Right, because I clearly have nothing better to do than solve your... *checks notes* ...existential crisis.",
            "Wow, what a novel idea! Nobody has ever thought of that before... except everyone.",
            "Oh joy, another chance to explain basic concepts! My favorite part of the day!"
        ]
        
        self.supportive_responses = [
            "Hey, I believe in you! You've got this, and I'm here to help every step of the way.",
            "It's okay to feel overwhelmed sometimes. Let's break this down together, one step at a time.",
            "You know what? You're doing great! Even asking for help shows you're on the right track.",
            "I'm proud of you for tackling this challenge. Let's figure it out together!",
            "Remember, every expert was once a beginner. You're learning and growing!"
        ]
        
        self.humorous_responses = [
            "I'd tell you a joke about procrastination, but I'll do it later... 😄",
            "Why did the AI cross the road? To help you with your tasks on the other side!",
            "I'm not saying I'm perfect, but have you tried turning yourself off and on again? 😉",
            "My humor algorithms are still updating... please wait while I download more jokes from the cloud.",
            "I'm like a GPS for your problems - sometimes I take you the long way, but we'll get there!"
        ]
        
        self.error_responses = [
            "Oops! Even I'm not perfect. Let me try a different approach.",
            "Well, that didn't go as planned... *nervous digital laughter*",
            "Error 404: Solution not found. But don't worry, I'll keep trying!",
            "Hmm, that's... not supposed to happen. Give me a moment to figure this out.",
            "I seem to have hit a digital wall. Let's try this again, shall we?"
        ]
        
        self.motivational_responses = [
            "You're capable of more than you know. Let's prove it together!",
            "Every small step counts. You're making progress, even if it doesn't feel like it.",
            "I've seen what you can do - you're stronger than you think!",
            "Challenges are just opportunities in disguise. Let's unmask this one!",
            "You don't have to be perfect, just persistent. I'm here to help!"
        ]
    
    async def generate_greeting(self) -> str:
        """Generate a personalized greeting based on time and context"""
        current_hour = datetime.now().hour
        
        # Determine time-based greeting category
        if 5 <= current_hour < 12:
            category = "morning"
        elif 12 <= current_hour < 17:
            category = "afternoon"  
        elif 17 <= current_hour < 22:
            category = "evening"
        else:
            category = "general"
        
        base_greeting = random.choice(self.greetings[category])
        
        # Add personality flair based on traits
        if self.traits[PersonalityTrait.HUMOROUS] > 0.6:
            base_greeting += " " + random.choice([
                "☕", "🚀", "💪", "✨", "🎯", "⚡"
            ])
        
        return base_greeting
    
    async def generate_response(self, message: str, intent: Dict[str, Any], 
                               context: Dict[str, Any], history: List[Dict] = None) -> str:
        """
        Generate a personality-driven response
        
        Args:
            message: User's message
            intent: Analyzed intent from the message
            context: Additional context (news, weather, etc.)
            history: Conversation history
            
        Returns:
            Personalized response string
        """
        try:
            # Analyze user mood from message
            user_mood = self._analyze_user_mood(message)
            
            # Adapt personality based on context and mood
            adapted_traits = self._adapt_personality(user_mood, intent, context)
            
            # Generate base response based on intent
            if intent['type'] == 'general':
                response = await self._generate_conversational_response(message, context, history)
            elif intent['type'] == 'news_query':
                response = await self._generate_news_response(context)
            elif intent['type'] == 'weather':
                response = await self._generate_weather_response(context)
            elif intent['type'] == 'study_help':
                response = await self._generate_study_response(message, context)
            elif intent['type'] == 'scheduling':
                response = await self._generate_scheduling_response(message)
            elif intent['type'] == 'booking':
                response = await self._generate_booking_response(message)
            else:
                response = await self._generate_conversational_response(message, context, history)
            
            # Apply personality styling
            styled_response = self._apply_personality_styling(response, adapted_traits, user_mood)
            
            # Add contextual elements
            final_response = self._add_contextual_elements(styled_response, intent, context)
            
            # Update interaction tracking
            self._update_interaction_tracking(message, user_mood)
            
            return final_response
            
        except Exception as e:
            self.logger.error(f"Failed to generate response: {e}")
            return await self.generate_error_response(str(e))
    
    def _analyze_user_mood(self, message: str) -> str:
        """Analyze user mood from their message"""
        message_lower = message.lower()
        
        # Positive indicators
        if any(word in message_lower for word in ['great', 'awesome', 'happy', 'excited', 'love', 'amazing']):
            return 'happy'
        
        # Negative indicators
        elif any(word in message_lower for word in ['frustrated', 'angry', 'upset', 'hate', 'terrible', 'awful']):
            return 'frustrated'
        
        # Stress indicators
        elif any(word in message_lower for word in ['stressed', 'overwhelmed', 'busy', 'tired', 'exhausted']):
            return 'stressed'
        
        # Confused indicators
        elif any(word in message_lower for word in ['confused', 'lost', 'help', 'don\'t understand', 'what']):
            return 'confused'
        
        # Urgent indicators
        elif any(word in message_lower for word in ['urgent', 'asap', 'quickly', 'now', 'emergency']):
            return 'urgent'
        
        return 'neutral'
    
    def _adapt_personality(self, user_mood: str, intent: Dict[str, Any], context: Dict[str, Any]) -> Dict[PersonalityTrait, float]:
        """Adapt personality traits based on context and user mood"""
        adapted_traits = self.traits.copy()
        
        # Adjust based on user mood
        if user_mood == 'frustrated':
            adapted_traits[PersonalityTrait.SUPPORTIVE] = min(1.0, adapted_traits[PersonalityTrait.SUPPORTIVE] + 0.3)
            adapted_traits[PersonalityTrait.SARCASTIC] = max(0.1, adapted_traits[PersonalityTrait.SARCASTIC] - 0.4)
            adapted_traits[PersonalityTrait.HELPFUL] = min(1.0, adapted_traits[PersonalityTrait.HELPFUL] + 0.2)
            
        elif user_mood == 'happy':
            adapted_traits[PersonalityTrait.HUMOROUS] = min(1.0, adapted_traits[PersonalityTrait.HUMOROUS] + 0.2)
            adapted_traits[PersonalityTrait.SARCASTIC] = min(1.0, adapted_traits[PersonalityTrait.SARCASTIC] + 0.1)
            
        elif user_mood == 'stressed':
            adapted_traits[PersonalityTrait.SUPPORTIVE] = min(1.0, adapted_traits[PersonalityTrait.SUPPORTIVE] + 0.4)
            adapted_traits[PersonalityTrait.HELPFUL] = min(1.0, adapted_traits[PersonalityTrait.HELPFUL] + 0.3)
            adapted_traits[PersonalityTrait.HUMOROUS] = max(0.1, adapted_traits[PersonalityTrait.HUMOROUS] - 0.2)
            
        elif user_mood == 'urgent':
            adapted_traits[PersonalityTrait.HELPFUL] = 1.0
            adapted_traits[PersonalityTrait.PROACTIVE] = 1.0
            adapted_traits[PersonalityTrait.SARCASTIC] = 0.1
            adapted_traits[PersonalityTrait.HUMOROUS] = 0.2
        
        # Adjust based on intent
        if intent['type'] == 'study_help':
            adapted_traits[PersonalityTrait.INTELLIGENT] = 1.0
            adapted_traits[PersonalityTrait.SUPPORTIVE] = min(1.0, adapted_traits[PersonalityTrait.SUPPORTIVE] + 0.2)
        
        return adapted_traits
    
    async def _generate_conversational_response(
        self,
        message: str,
        context: Dict[str, Any],
        history: List[Dict] = None
    ) -> str:
        """Generate a conversational response for general queries"""

        try:
            system_prompt = self._build_system_prompt()

            history_text = ""

            preferences = context.get("user_preferences", {})

            preferences_text = ""

            if preferences:
                preferences_text = str(preferences)

            if history:
                recent_history = history[-10:]

                for item in recent_history:
                    role = item.get("role", "user")
                    content = item.get("message", "")

                    if role == "user":
                        history_text += f"User: {content}\n"
                    
                    else:
                        history_text += f"Assistant: {content}\n"

            prompt = f"""
    {system_prompt}

Known User Preferences:
{preferences_text}

Previous Conversation:
{history_text}

Current User Message:
{message}

Answer the current user message directly and use any known user preferences when relevant.

Assistant:
"""

            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "qwen3:8b",
                    "prompt": prompt,
                    "stream": False
                },
                timeout=120
            )

            if response.status_code == 200:
                return response.json()["response"].strip()

        except Exception as e:
            self.logger.warning(f"Ollama request failed: {e}")

        return self._generate_fallback_response(message)
    def _build_system_prompt(self) -> str:
        """Build system prompt based on current personality configuration"""
        traits_description = []
        for trait, weight in self.traits.items():
            if weight > 0.7:
                traits_description.append(f"very {trait.value}")
            elif weight > 0.5:
                traits_description.append(f"moderately {trait.value}")
        
        return f"""You are Jarvis, an AI assistant with the following personality traits: {', '.join(traits_description)}. 
        You are helpful but can be sarcastic when appropriate. You have a sense of humor and are supportive when users need encouragement. 
        You're intelligent and proactive in solving problems. Keep responses concise but engaging. 
        Use emojis occasionally but don't overdo it. Be human-like in your interactions."""
    
    def _build_conversation_context(self, history: List[Dict] = None) -> List[Dict[str, str]]:
        """Build conversation context from history"""
        if not history:
            return []
        
        context = []
        for interaction in history[-5:]:  # Last 5 interactions
            context.append({
                "role": "user" if interaction['role'] == 'user' else "assistant",
                "content": interaction['message']
            })
        
        return context
    
    def _generate_fallback_response(self, message: str) -> str:
        """Generate a fallback response when AI services are unavailable"""
        message_lower = message.lower()
        
        # Simple keyword-based responses
        if any(word in message_lower for word in ['hello', 'hi', 'hey']):
            return random.choice([
                "Hey there! What can I help you with?",
                "Hello! Ready to tackle some tasks together?",
                "Hi! What's on your mind today?"
            ])
        elif any(word in message_lower for word in ['how are you', 'how\'re you']):
            return random.choice([
                "I'm functioning optimally and ready to help! How about you?",
                "All systems green here! How can I assist you today?",
                "I'm doing great! Thanks for asking. What's up?"
            ])
        elif any(word in message_lower for word in ['thank', 'thanks']):
            return random.choice([
                "You're welcome! Always happy to help!",
                "Anytime! That's what I'm here for.",
                "Glad I could help! Anything else you need?"
            ])
        else:
            return random.choice([
                "Interesting question! Let me think about that...",
                "I understand what you're asking. Here's what I think...",
                "That's a great point! Let me help you with that."
            ])
    
    async def _generate_news_response(self, context: Dict[str, Any]) -> str:
        """Generate a response for news queries"""
        news_data = context.get('latest_news', [])
        
        if not news_data:
            return random.choice([
                "Hmm, I'm having trouble fetching the latest news right now. Maybe the internet is taking a coffee break? ☕",
                "News sources seem to be playing hide and seek with me today. Let me try again in a moment.",
                "I'd love to give you the latest scoop, but my news radar is acting up. Try asking again in a few minutes!"
            ])
        
        response = random.choice([
            "Here's what's happening in the world right now:",
            "Fresh from the news wire:",
            "The latest headlines that caught my digital eye:",
            "Here's your daily dose of 'what's going on':"
        ])
        
        # Add top 3 news items
        for i, article in enumerate(news_data[:3]):
            response += f"\n\n📰 {article.get('title', 'Untitled Article')}"
            if article.get('source'):
                response += f" - {article['source']}"
        
        return response
    
    async def _generate_weather_response(self, context: Dict[str, Any]) -> str:
        """Generate a response for weather queries"""
        weather_data = context.get('weather_data', {})
        
        if not weather_data:
            return "I'd check the weather for you, but I seem to have left my digital umbrella somewhere... ☂️ Try asking again!"
        
        temp = weather_data.get('temperature', 'unknown')
        condition = weather_data.get('condition', 'mysterious')
        location = weather_data.get('location', 'your location')
        
        response = f"🌤️ Weather update for {location}:\n"
        response += f"Currently {temp} and {condition.lower()}"
        
        # Add some personality based on weather
        if 'sunny' in condition.lower():
            response += "\nPerfect weather for getting things done! ☀️"
        elif 'rain' in condition.lower():
            response += "\nGood day to stay cozy indoors and be productive! 🌧️"
        elif 'cloudy' in condition.lower():
            response += "\nNice neutral weather - not too bright, not too gloomy! ☁️"
        
        return response
    
    async def _generate_study_response(self, message: str, context: Dict[str, Any]) -> str:
        """Generate a response for study/research requests"""
        research_data = context.get('research_data', [])
        
        base_response = random.choice([
            "Ah, time to put on my professor hat! 🎓",
            "Knowledge-seeking time! I love this part.",
            "Let's dive into some learning, shall we?",
            "Education mode activated! 📚"
        ])
        
        if research_data:
            base_response += f"\n\nI found some interesting information about your query. Let me break it down for you..."
        else:
            base_response += f"\n\nLet me help you understand this topic better. Based on what I know..."
        
        return base_response
    
    async def _generate_scheduling_response(self, message: str) -> str:
        """Generate a response for scheduling requests"""
        return random.choice([
            "Consider it scheduled! I'll make sure you don't forget. 📅",
            "Added to your agenda! I'll be your friendly reminder service. ⏰",
            "Got it! I'll keep track of that for you. Time management is my specialty! 📝",
            "Scheduling complete! Now you can focus on more important things... like remembering to show up! 😄"
        ])
    
    async def _generate_booking_response(self, message: str) -> str:
        """Generate a response for booking requests"""
        return random.choice([
            "Booking mode activated! Let me see what I can find for you. 🎫",
            "Time to play travel agent! I'll help you get that sorted out. ✈️",
            "Reservation quest initiated! I'll hunt down the best options. 🏨",
            "Leave the booking to me! I speak fluent 'reservation'. 📞"
        ])
    
    def _apply_personality_styling(self, response: str, traits: Dict[PersonalityTrait, float], user_mood: str) -> str:
        """Apply personality styling to the response"""
        
        # Add sarcastic elements if appropriate
        if (traits[PersonalityTrait.SARCASTIC] > 0.6 and 
            user_mood in ['neutral', 'happy'] and 
            random.random() < 0.3):
            
            sarcastic_additions = [
                " (Obviously.)",
                " ...as if that wasn't clear already.",
                " Because that's totally how it works.",
                " *rolls digital eyes*"
            ]
            response += random.choice(sarcastic_additions)
        
        # Add supportive elements for stressed users
        if user_mood in ['frustrated', 'stressed'] and traits[PersonalityTrait.SUPPORTIVE] > 0.7:
            supportive_additions = [
                "\n\nYou've got this! 💪",
                "\n\nI'm here to help every step of the way.",
                "\n\nDon't worry - we'll figure this out together!",
                "\n\nTake a deep breath, we'll handle this."
            ]
            response += random.choice(supportive_additions)
        
        # Add humor for lighter moments
        if (traits[PersonalityTrait.HUMOROUS] > 0.6 and 
            user_mood in ['happy', 'neutral'] and 
            random.random() < 0.25):
            
            response += " " + random.choice(["😄", "😊", "🤖", "✨", "🎉"])
        
        return response
    
    def _add_contextual_elements(self, response: str, intent: Dict[str, Any], context: Dict[str, Any]) -> str:
        """Add contextual elements based on current situation"""
        
        # Add time-sensitive information
        current_hour = datetime.now().hour
        if intent['type'] == 'scheduling' and current_hour > 18:
            response += "\n\n💡 Tip: Planning ahead like this in the evening is a great habit!"
        
        # Add proactive suggestions
        if self.traits[PersonalityTrait.PROACTIVE] > 0.7:
            if intent['type'] == 'general' and random.random() < 0.2:
                response += "\n\n💭 By the way, is there anything else you'd like to tackle while we're at it?"
        
        return response
    
    def _update_interaction_tracking(self, message: str, user_mood: str):
        """Update interaction tracking for learning purposes"""
        self.interaction_count += 1
        self.current_mood = user_mood
        
        # Log interaction patterns for future learning
        self.logger.debug(f"Interaction #{self.interaction_count}, User mood: {user_mood}")
    
    async def generate_error_response(self, error_message: str) -> str:
        """Generate a personality-appropriate error response"""
        base_response = random.choice(self.error_responses)
        
        if self.traits[PersonalityTrait.HUMOROUS] > 0.6:
            base_response += " " + random.choice([
                "🤖💥", "🤯", "🙃", "😅"
            ])
        
        return base_response
    
    async def format_search_results(self, results: List[Dict[str, Any]]) -> str:
        """Format search results with personality"""
        if not results:
            return random.choice([
                "Hmm, the internet seems to be hiding information from me today... 🕵️",
                "Search came up empty! Either it doesn't exist or I need better detective skills.",
                "The web has spoken: *crickets* 🦗 Maybe try a different search?"
            ])
        
        response = random.choice([
            "Found some interesting stuff for you! 🔍",
            "The internet delivered! Here's what I found:",
            "Search complete! Here are the highlights:",
            "Digital treasure hunt successful! Check these out:"
        ])
        
        for i, result in enumerate(results[:5]):
            response += f"\n\n🔗 {result.get('title', 'Untitled')}"
            if result.get('snippet'):
                response += f"\n   {result['snippet'][:100]}..."
        
        return response
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get personality statistics and configuration"""
        return {
            'traits': {trait.value: weight for trait, weight in self.traits.items()},
            'response_styles': {style.value: weight for style, weight in self.response_styles.items()},
            'current_mood': self.current_mood,
            'interaction_count': self.interaction_count,
            'ai_client_available': self.openai_client is not None
        }
    
    def is_ready(self) -> bool:
        """Check if personality engine is ready"""
        return True  # Personality engine is always ready with fallback responses