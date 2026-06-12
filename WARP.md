# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Development Commands

### Installation and Setup
```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Initial setup (creates directories and checks environment)
python main.py --setup

# Configure environment variables
cp .env.example .env
# Edit .env with your API keys
```

### Running the Application
```bash
# Start Jarvis in interactive mode
python main.py

# Run with custom configuration
python main.py --config custom.yaml

# Run with debug logging
python main.py --log-level DEBUG

# Run setup mode
python main.py --setup
```

### Testing and Quality Assurance
```bash
# Run tests
pytest tests/

# Code linting
flake8 src/

# Type checking
mypy src/

# Code formatting
black src/

# Run a single test file
pytest tests/test_specific_module.py -v
```

## Project Architecture

### Core Components

**Main Entry Point (`main.py`)**
- CLI argument parsing and application startup
- Interactive chat interface with command handling
- Logging configuration and error handling

**Assistant Core (`src/core/assistant.py`)**
- `JarvisAssistant` - Main AI assistant orchestrator
- Intent analysis and response generation pipeline
- Component coordination (personality, internet, scheduler, services)
- Memory and user preference management

**Personality Engine (`src/personality/personality_engine.py`)**
- Dynamic personality traits (helpful, sarcastic, humorous, supportive)
- Context-aware response generation with mood adaptation
- OpenAI integration with fallback response templates
- Interaction tracking and learning capabilities

**Internet Connectivity (`src/web/internet_connector.py`)**
- Multi-source web scraping with user agent rotation
- Real-time news aggregation from RSS feeds
- Search engine integration (Google, DuckDuckGo)
- Academic research capabilities and weather data

### Component Architecture Pattern
The application follows a modular architecture where:
- `JarvisAssistant` acts as the central coordinator
- Each component (personality, internet, scheduler, services) is independently initializable
- Components communicate through the main assistant class
- All components implement `is_ready()` status checking

### Configuration System
- YAML-based configuration in `config/config.yaml`
- Environment variable support via `.env` file
- Runtime configuration with command-line arguments
- Personality traits and response styles are configurable

### Data Flow
1. User input → Intent analysis → Context gathering
2. Context + Intent → Personality engine → Response generation
3. Action execution (if required) → Memory storage
4. Background services (news monitoring, scheduling) run independently

## Development Guidelines

### Component Integration
When adding new features:
- Create new components in appropriate `src/` subdirectories
- Implement `is_ready()` method for status checking
- Initialize components in `JarvisAssistant.__init__()`
- Add component status to `get_status()` method

### Personality System
- All user-facing responses should go through `PersonalityEngine`
- Use trait weights to influence response styling
- Implement mood detection for contextual adaptation
- Provide fallback responses when AI services are unavailable

### Internet Features
- Use `InternetConnector` for all web-based data retrieval
- Implement proper caching for expensive operations
- Rotate user agents and respect rate limits
- Handle failures gracefully with meaningful error messages

### Security Considerations
- All API keys must be stored in `.env` file
- Use `SecurityManager` for encryption operations
- Never log sensitive information
- Implement input sanitization for user data

### Async/Await Usage
The codebase is primarily async-based:
- Use `async/await` for all I/O operations
- Background tasks use `asyncio.create_task()`
- Properly handle task cancellation in `stop()` methods

## File Structure Context
- `src/core/` - Main assistant logic and coordination
- `src/personality/` - Human-like interaction and response generation  
- `src/web/` - Internet connectivity and information gathering
- `src/scheduler/` - Task scheduling and reminder system
- `src/services/` - External service integrations (booking, email, etc.)
- `src/utils/` - Shared utilities (database, memory, security)
- `config/` - YAML configuration files
- `logs/` - Application logs (created automatically)
- `data/` - User data and databases (created automatically)

## Common Development Patterns

### Adding New Intent Types
1. Add intent detection logic in `assistant.py._analyze_intent()`
2. Implement context gathering in `_gather_context()`
3. Add response generation in `PersonalityEngine`
4. Execute actions in `_execute_action()`

### Configuration Access
All components receive the config object in `__init__()`. Access configuration values with:
```python
self.config.get('setting_name', default_value)
```

### Error Handling
Use personality-appropriate error responses:
```python
return await self.personality_engine.generate_error_response(str(e))
```

### Background Tasks
Start background monitoring in component `start()` methods:
```python
asyncio.create_task(self._background_task())
```