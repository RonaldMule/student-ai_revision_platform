# AI Revision Platform - Developer Guide

## Project Overview

The AI Revision Platform is an intelligent learning and revision system designed to enhance the educational experience for students and educators. The platform leverages artificial intelligence to provide personalized learning materials, automated question generation, and performance tracking.

### Core Objectives

1. **Personalized Learning**: Adapt content and recommendations based on individual student performance and learning patterns.
2. **Automated Assessment**: Generate and grade quizzes and assignments using AI.
3. **Interactive Study Materials**: Provide dynamic, engaging study materials including flashcards, summaries, and practice questions.
4. **Performance Analytics**: Track and visualize student progress and identify areas for improvement.
5. **Collaborative Learning**: Enable students and teachers to interact through discussion forums and shared workspaces.

## Technology Stack

### Backend
- **Framework**: FastAPI (Python)
- **Database**: PostgreSQL
- **Vector Database**: FAISS (for semantic search)
- **Authentication**: JWT (JSON Web Tokens)
- **AI/ML**: Transformers for NLP tasks
- **API Documentation**: OpenAPI/Swagger

### Frontend
- **Framework**: React.js
- **State Management**: Redux
- **Styling**: CSS3 with a responsive design framework
- **Charts/Visualization**: Chart.js or similar

### DevOps
- **Containerization**: Docker
- **CI/CD**: GitHub Actions
- **Testing**: Pytest (backend), Jest (frontend)

## Getting Started

### Prerequisites

- Python 3.9+
- Node.js 16+
- PostgreSQL 13+
- Docker (optional, for containerized deployment)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd ai_revision_platform
   ```

2. **Set up Python environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   Copy `.env.example` to `.env` and update the values:
   ```bash
   cp .env.example .env
   ```

4. **Initialize the database**
   ```bash
   python migrations/apply_migrations.py
   ```

5. **Start the development server**
   ```bash
   python run_server.py
   ```

6. **Set up the frontend** (in a new terminal)
   ```bash
   cd frontend
   npm install
   npm start
   ```

## Project Structure

```
ai_revision_platform/
├── api/                  # API endpoints and routes
├── core/                 # Core application logic
│   ├── auth.py           # Authentication and authorization
│   ├── database.py       # Database connection and models
│   ├── embedding.py      # Text embedding utilities
│   └── llm_service.py    # LLM integration
├── migrations/           # Database migrations
├── static/               # Static files
│   └── auth/             # Authentication-related static files
├── tests/                # Test files
├── utils/                # Utility functions
├── .env.example          # Example environment variables
├── docker-compose.yml    # Docker Compose configuration
├── main.py               # Application entry point
└── requirements.txt      # Python dependencies
```

## Authentication System

The platform uses JWT (JSON Web Tokens) for authentication. Key components:

- **User Roles**: Student, Teacher, Admin
- **Endpoints**:
  - `POST /api/v1/auth/register` - User registration
  - `POST /api/v1/auth/token` - Get access token
  - `GET /api/v1/auth/me` - Get current user profile
  - `POST /api/v1/auth/refresh` - Refresh access token
  - `POST /api/v1/auth/logout` - Invalidate tokens

## Development Workflow

1. **Branching Strategy**
   - `main` - Production-ready code
   - `develop` - Integration branch for features
   - `feature/*` - Feature branches
   - `bugfix/*` - Bug fix branches

2. **Code Style**
   - Python: Follow PEP 8
   - JavaScript: Follow Airbnb Style Guide
   - Use type hints in Python
   - Document public APIs with docstrings

3. **Testing**
   - Write unit tests for new features
   - Run tests before pushing code
   - Maintain good test coverage (>80%)

## API Documentation

API documentation is available at `http://localhost:8000/docs` when the development server is running. This interactive documentation allows you to test API endpoints directly from your browser.

## Troubleshooting

### Common Issues

1. **Database Connection Issues**
   - Ensure PostgreSQL is running
   - Verify credentials in `.env`
   - Check database logs for errors

2. **Dependency Issues**
   - Delete `venv` and reinstall dependencies
   - Ensure Python and Node.js versions are compatible

3. **Authentication Problems**
   - Verify JWT_SECRET_KEY in `.env`
   - Check token expiration times
   - Ensure proper headers are sent with requests

## Getting Help

- Check the project's issue tracker for known issues
- Consult the API documentation
- Reach out to the development team on Slack/email
- Review the project's wiki for additional resources

## License

[Specify your project's license here]

---

*Last updated: July 2025*
