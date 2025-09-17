# AI Revision Platform

An intelligent learning platform that provides personalized revision using AI, adaptive learning, and past paper integration.

## Development Setup

### Prerequisites
- Docker and Docker Compose
- Python 3.9+
- Node.js 16+ (for frontend)
- Git

### Quick Start
1. Clone the repository
2. Run `docker-compose up -d`
3. Access the API at `http://localhost:8000`
4. Access the frontend at `http://localhost:3000`

## Project Structure

```
ai_revision_platform/
├── backend/               # FastAPI application
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── core/         # Core functionality
│   │   ├── db/           # Database models and migrations
│   │   ├── services/     # Business logic
│   │   └── main.py       # FastAPI application entry point
│   ├── requirements.txt  # Python dependencies
│   └── Dockerfile
├── frontend/             # React application
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml    # Development environment
└── .github/workflows/    # CI/CD workflows
```

## Development

### Backend
1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```
3. Run the development server:
   ```bash
   uvicorn app.main:app --reload
   ```

### Frontend
1. Install dependencies:
   ```bash
   cd frontend
   npm install
   ```
2. Run the development server:
   ```bash
   npm start
   ```

## Testing

Run tests:
```bash
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

## Deployment

### Production
1. Build and push Docker images:
   ```bash
   docker-compose -f docker-compose.prod.yml build
   docker-compose -f docker-compose.prod.yml push
   ```
2. Deploy to production server:
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

## License

MIT
