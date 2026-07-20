# CareerPilot AI

AI-powered job search and career assistant.

## Tech Stack
- FastAPI
- Streamlit
- SQLAlchemy
- Python

## Folder Structure
- `backend/`: FastAPI backend application.
  - `app/`: FastAPI entry point.
  - `api/v1/`: Versioned HTTP routers.
  - `domains/`: Business-domain schemas and logic.
  - `integrations/`: External job-source clients.
  - `common/`: Configuration shared by the backend.
- `frontend/`: Streamlit frontend application.

## How to run the backend
1. Navigate to the `backend/` directory: `cd backend`
2. Install dependencies: `pip install -r requirements.txt`
3. Run the server: `uvicorn app.main:app --reload`

Phase 1 endpoints:
- `GET /health`
- `GET /api/v1/jobs/search?query=python&limit=10`

## How to run Streamlit
1. Navigate to the `frontend/` directory: `cd frontend`
2. Install dependencies if not already installed: `pip install streamlit`
3. Run the app: `streamlit run streamlit_app.py`
