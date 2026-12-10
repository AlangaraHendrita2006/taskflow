# TaskFlow

A beginner-friendly task manager built with HTML, CSS, JavaScript, Flask and SQLite.

## Features
- User registration and login
- Password hashing
- Session-based login protection
- User-specific task data
- Add, view, complete/undo and delete tasks
- Total, pending and completed summaries
- All, pending and completed filters
- Responsive dashboard layout

## Project structure
```text
taskflow/
├── backend/
│   └── app.py
├── database/
│   └── taskflow.db  (created automatically)
├── frontend/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── style.css
│   ├── auth.css
│   ├── auth.js
│   └── script.js
└── requirements.txt
```

## Run locally (Windows PowerShell)
1. Open the project folder in VS Code.
2. In the terminal:
   ```powershell
   py -m venv .venv
   .venv\\Scripts\\Activate.ps1
   pip install -r requirements.txt
   ```
3. Start backend:
   ```powershell
   cd backend
   python app.py
   ```
4. Open `frontend/login.html` with VS Code Live Server.
5. Register a new account, then login.

Important: Use the same hostname for frontend and backend. The supplied CORS list supports Live Server on localhost/127.0.0.1 ports 5500 and 5501.

## Before deployment
- Set a strong random `TASKFLOW_SECRET_KEY` environment variable.
- Use HTTPS and set `SESSION_COOKIE_SECURE=True`.
- Configure CORS to only allow the deployed frontend origin.
- Use a production WSGI server; do not use Flask debug mode in production.
- Add CSRF protection and rate limiting before exposing the app publicly.
