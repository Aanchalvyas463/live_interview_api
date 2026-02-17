# Live AI Interview API

A sophisticated AI-powered interview system that conducts live, interactive interviews with candidates using voice recognition, natural language processing, and multiple AI providers.

## 🚀 Features

- **Multi-Provider AI Support**: Gemini, OpenAI, and OpenRouter integration with automatic fallback
- **Voice Interaction**: Speech-to-Text (Whisper) and Text-to-Speech (Kokoro) capabilities
- **Dynamic Question Generation**: Contextual questions based on resume and job requirements
- **Real-time Answer Evaluation**: Intelligent assessment of candidate responses
- **Interview Management**: Complete session lifecycle with timeout and knockout handling
- **Report Generation**: Comprehensive interview reports with scoring and feedback
- **Redis Storage**: Session management with Redis backend
- **RESTful API**: Clean FastAPI endpoints with automatic documentation

## 📁 Project Structure

```
interview_api/
├── app/
│   ├── api/v1/
│   │   └── interview.py          # Main API endpoints
│   ├── config.py                 # Application configuration
│   ├── main.py                   # FastAPI application entry point
│   ├── models/                   # Pydantic data models
│   │   ├── interview.py          # Interview session models
│   │   ├── question.py           # Question models
│   │   ├── answer.py             # Answer models
│   │   └── report.py             # Report models
│   ├── providers/                # AI provider implementations
│   │   ├── base.py               # Base provider interface
│   │   ├── gemini_provider.py    # Google Gemini integration
│   │   ├── openai_provider.py    # OpenAI integration
│   │   ├── openrouter_provider.py # OpenRouter integration
│   │   └── provider_factory.py   # Provider factory pattern
│   ├── services/                 # Core business logic
│   │   ├── interview_engine.py   # Main interview orchestration
│   │   ├── question_generator.py # Dynamic question generation
│   │   ├── answer_evaluator.py   # Answer evaluation logic
│   │   ├── report_generator.py   # Interview report generation
│   │   ├── voice_service.py      # Speech-to-Text service
│   │   └── tts_service.py        # Text-to-Speech service
│   ├── storage/                  # Data persistence
│   │   ├── session_store.py      # Redis session management
│   │   └── database.py           # Database utilities
│   └── utils/                    # Utility functions
│       ├── audio_utils.py        # Audio file handling
│       └── exceptions.py         # Custom exceptions
├── static/                       # Static files (audio storage)
├── .env                         # Environment variables
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## 🛠️ Technology Stack

- **Framework**: FastAPI 0.104.1
- **AI Providers**: 
  - Google Generative AI (Gemini)
  - OpenAI GPT models
  - OpenRouter (multiple model access)
- **Speech Processing**:
  - OpenAI Whisper (Speech-to-Text)
  - Kokoro TTS (Text-to-Speech)
- **Storage**: Redis for session management
- **Validation**: Pydantic for data validation
- **Server**: Uvicorn ASGI server

## 📋 Requirements

- Python 3.8+
- Redis server running locally
- FFmpeg for audio processing
- API keys for at least one AI provider

## 🚀 Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd interview_api
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   Copy `.env` file and configure your API keys:
   ```env
   # AI Provider API Keys
   GEMINI_API_KEY="your_gemini_api_key"
   OPENAI_API_KEY="your_openai_api_key"
   OPENROUTER_API_KEY="your_openrouter_api_key"
   
   # Redis Configuration
   REDIS_URL=redis://localhost:6379
   ```

4. **Start Redis server**:
   ```bash
   redis-server
   ```

5. **Run the application**:
   ```bash
   python app/main.py
   ```

The API will be available at `http://localhost:8000`

## 📚 API Documentation

Once running, visit:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## 🔌 API Endpoints

### Interview Management

#### Start Interview
```http
POST /v1/interview/live/start
```

**Request Body**:
```json
{
  "candidate_id": "candidate_123",
  "job_id": "job_456",
  "resume_data": {
    "experience": ["5 years software engineering"],
    "skills": ["Python", "JavaScript", "React"]
  },
  "job_requirements": {
    "position": "Senior Software Engineer",
    "required_skills": ["Python", "React", "AWS"]
  },
  "recruiter_questions": ["Tell me about your experience with cloud services"]
}
```

**Response**:
```json
{
  "session_id": "uuid-session-id",
  "question": "Can you describe your experience with Python?",
  "audio_url": "/static/audio/question_1.wav",
  "question_number": 1,
  "total_questions": 8,
  "message": "Interview started successfully"
}
```

#### Submit Answer
```http
POST /v1/interview/live/answer
```

**Request Body**:
```json
{
  "session_id": "uuid-session-id",
  "transcript": "I have been working with Python for 5 years...",
  "audio_url": "/static/audio/answer_1.wav"
}
```

**Response**:
```json
{
  "status": "continue",
  "next_question": "What specific Python frameworks have you used?",
  "audio_url": "/static/audio/question_2.wav",
  "question_number": 2,
  "total_questions": 8
}
```

#### End Interview
```http
POST /v1/interview/live/end/{session_id}
```

#### Get Interview Report
```http
GET /v1/interview/live/report/{session_id}
```

#### Upload Audio Answer
```http
POST /v1/interview/live/answer/audio
```

**Form Data**:
- `session_id`: Interview session ID
- `audio`: Audio file (WAV, MP3, M4A)

### Utility Endpoints

#### Health Check
```http
GET /health
```

#### Root Info
```http
GET /
```

## 🧠 Core Components

### Interview Engine
The main orchestrator that manages the interview flow, handles state transitions, and coordinates between different services.

### Question Generator
Creates contextual questions based on:
- Candidate's resume data
- Job requirements
- Previous answers
- Interview progress

### Answer Evaluator
Analyzes candidate responses using AI to provide:
- Relevance scoring
- Technical accuracy assessment
- Communication quality evaluation
- Follow-up question suggestions

### Voice Services
- **Speech-to-Text**: Converts audio answers to text using Whisper
- **Text-to-Speech**: Generates audio questions using Kokoro TTS

### Provider Factory
Manages multiple AI providers with automatic fallback:
1. Primary provider (configurable: Gemini, OpenAI, OpenRouter)
2. Fallback providers in order of preference
3. Error handling and provider switching

## ⚙️ Configuration

### Interview Settings
- `MAX_INTERVIEW_DURATION_MINUTES`: Maximum interview length (default: 12)
- `MIN_QUESTIONS`: Minimum number of questions (default: 6)
- `MAX_QUESTIONS`: Maximum number of questions (default: 10)
- `MAX_FOLLOWUPS_PER_QUESTION`: Follow-up question limit (default: 2)

### AI Provider Configuration
- `DEFAULT_PROVIDER`: Primary AI provider (gemini, openai, openrouter)
- `FALLBACK_PROVIDERS`: Backup providers in order

## 🔧 Development

### Running Tests
```bash
# Test individual components
python test_gemini.py
python test_voice.py
python test_interview.py
```

### Audio Testing
Test audio files are included:
- `test_audio.wav`: Sample audio for testing
- `to_transcribe.wav`: Audio for transcription testing

## 🚨 Error Handling

The API includes comprehensive error handling:
- Provider fallback mechanisms
- Session timeout management
- Audio processing error recovery
- Graceful degradation when services are unavailable

## 📊 Monitoring

### Health Endpoints
- `/health`: Service health status
- Application logging with structured format
- Redis connection monitoring

### Logging
Comprehensive logging for:
- Interview session lifecycle
- AI provider interactions
- Audio processing events
- Error tracking and debugging

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
1. Check the API documentation at `/docs`
2. Review the application logs
3. Verify Redis connectivity
4. Ensure API keys are properly configured

---

**Note**: This API is designed to be the backend for a live interview application. Frontend integration should handle audio recording, playback, and real-time user interaction.