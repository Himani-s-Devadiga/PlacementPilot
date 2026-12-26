# PlacementPilot 🎓

**An AI-powered placement preparation and management platform**

PlacementPilot is a web-based platform designed to help students prepare for campus placements and manage their placement journey. It aims to bring placement-related resources, preparation tools, and progress management into one integrated platform.

## 🚀 Project Overview

PlacementPilot is being developed to simplify the placement preparation process for students while providing a structured platform for placement-related activities.

The project follows a modular architecture with a React frontend, FastAPI backend, and PostgreSQL database.

## 🛠️ Tech Stack

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS

### Backend
- Python
- FastAPI
- SQLAlchemy
- Alembic

### Database
- PostgreSQL

### Authentication & Security
- JWT-based authentication
- Password hashing
- Email verification
- Refresh token management
- Password reset functionality
- Role-based access control

## ✅ Implemented Modules
- completed module 2

### Module 1: Authentication & User Management

- Student registration and login
- Email verification
- Secure password hashing
- JWT access tokens
- Refresh token lifecycle management
- Forgot and reset password functionality
- Student and admin roles
- Protected frontend routes
- Admin user management
- User activation and deactivation

## 📂 Project Structure

```text
PlacementPilot/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   ├── migrations/
│   ├── scripts/
│   └── requirements.txt
│
├── src/
│   ├── components/
│   ├── pages/
│   └── App.tsx
│
├── .gitignore
└── README.md
```

## ⚙️ Getting Started

### Prerequisites

Make sure you have the following installed:

- Python 3.10+
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Himani-s-Devadiga/PlacementPilot.git
cd PlacementPilot
```

### 2. Backend Setup

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Configure the required environment variables in your backend `.env` file, including database credentials, JWT secrets, email/SMTP settings, and application URLs.

Run database migrations:

```powershell
alembic upgrade head
```

Start the backend server:

```powershell
uvicorn app.main:app --reload
```

Backend API documentation:

`http://127.0.0.1:8000/docs`

### 3. Frontend Setup

Open another terminal at the project root:

```powershell
npm install
npm run dev
```

The frontend will be available at:

`http://localhost:5173`

## 🔐 Security

- Passwords are securely hashed.
- Access tokens are validated on protected endpoints.
- Refresh tokens are stored as hashes in the database.
- Email verification is required for account access.
- Role-based authorization protects administrative endpoints.
- Sensitive configuration values are stored in environment variables.

## 🧪 Testing

Backend tests:

```powershell
cd backend
pytest -v
```

Frontend production build:

```powershell
npm run build
```

## 📌 Development Status

PlacementPilot is currently under active development.

The authentication and user management module has been implemented, tested, committed, and pushed to the main GitHub branch. Additional modules are planned as development progresses.

## 👩‍💻 Developer

**Himani S. Devadiga**

B.E. Computer Science and Engineering (Data Science)

GitHub: [Himani-s-Devadiga](https://github.com/Himani-s-Devadiga)

---

*PlacementPilot — Preparing students for better placement opportunities.*
