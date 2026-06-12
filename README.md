# Jarvis AI Assistant

A local AI-powered personal assistant built with Python, Ollama, and SQLite.

## Features

* Conversational AI powered by local LLMs through Ollama
* Persistent memory system with SQLite storage
* User preference learning and retrieval
* Context-aware conversations
* Interactive quiz generation on any subject
* Automatic answer evaluation
* Detailed explanations after each quiz answer
* Personalized responses using stored user information
* Modular architecture for future integrations

## Technologies Used

* Python
* SQLite
* Ollama
* Qwen3
* AsyncIO

## Example Commands

### Memory System

remember favorite_color = blue

show memories

what is my favorite color?

forget favorite_color

### Quiz System

quiz me on DBMS

quiz me on Data Structures

quiz me on Applied Linear Algebra

The assistant generates a multiple-choice question, evaluates the answer, and provides a detailed explanation.

## Project Structure

src/
├── core/
├── personality/
├── services/
├── scheduler/
├── utils/
└── web/

## Future Improvements

* Multi-question quiz mode
* Quiz score tracking
* Better model configuration management
* Voice interaction
* Enhanced study assistant capabilities

## Author

Vishwesh
