# AttendX

AttendX is a modern, web-based Student Attendance Tracking application via Facial Recognition. It provides a comprehensive solution for managing attendance with distinct interfaces for Admins, Teachers, and Students. The platform integrates a FastAPI backend for handling logic and facial recognition APIs, a lightweight Vanilla HTML/JS frontend, and a Supabase PostgreSQL database for robust data management.

## Features

*   **Role-Based Access Control:** Separate login and dashboards for **Admin**, **Teacher**, and **Student**.
*   **Facial Recognition Attendance:** Students upload photo data, allowing the system to use facial recognition for automated attendance.
*   **Student Registration:** Students can register with alphanumeric roll numbers and upload their profile details + photos.
*   **Teacher Dashboard:** Teachers can observe attendance records and manage classes.
*   **Admin Dashboard:** Comprehensive control over user accounts and system configuration.
*   **Secure Authentication:** Secure logins and API interactions utilizing robust session tokens & JWT validation.

## Tech Stack

*   **Frontend:** Vanilla Web (HTML, CSS, JavaScript)
*   **Backend:** Python, FastAPI, Uvicorn
*   **Database:** Supabase (PostgreSQL), with RLS (Row Level Security) and Supabase Auth.
*   **Facial Recognition:** Python `face_recognition` models via `face_service.py`

## Project Structure

```
AttendX/
├── attendx-backend/        # FastAPI application (Python)
│   ├── app/                # Application routes, models, auth, and database modules
│   │   ├── routes/         # Endpoint definitions (admin, auth, student, teacher)
│   │   ├── services/       # Core business logic (e.g., face_service.py)
│   │   └── models/         # Pydantic schemas and metadata
│   ├── main.py             # FastAPI entry point
│   ├── requirements.txt    # Python dependencies
│   └── .env                # Backend environment variables
├── frontend/               # Standard web frontend (HTML/JS/CSS)
│   ├── index.html          # Main application entry point
│   └── api.js              # Fetch handlers and CORS configuration
└── supabase/               # SQL scripts for DB initialization & RLS policies
    ├── phase1_setup.sql    # Core tables schemas
    └── phase9_rls.sql      # Database security policies
```

## Setup Instructions

### 1. Database Setup (Supabase)

1. Create a new project in [Supabase](https://supabase.com).
2. Go to the SQL Editor in your Supabase dashboard and run the migrations found in the `supabase/` folder:
    * Run `supabase/phase1_setup.sql` to initialize tables.
    * Run `supabase/phase9_rls.sql` to configure Row Level Security.
3. Grab your `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` from the Project Settings -> API.

### 2. Backend Setup

The backend requires Python 3.9+.

1. Navigate to the backend directory:
   ```bash
   cd attendx-backend
   ```
2. Create and activate a virtual environment (optional but recommended):
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```
3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create a `.env` file in the `attendx-backend` directory and add your Supabase credentials:
   ```env
   SUPABASE_URL="yoursupabaseurl"
   SUPABASE_SERVICE_ROLE_KEY="yourservicekey"
   ```
5. Start the FastAPI server:
   ```bash
   python -m uvicorn main:app --reload --port 8000
   ```

### 3. Frontend Setup

The frontend operates as a static site and just requires a local web server to prevent CORS issues.

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Start a local server:
   ```bash
   # Using npx (Node.js)
   npx serve .
   
   # OR using Python
   python -m http.server 3000
   ```
3. Open your browser and navigate to `http://localhost:3000`.

## Contribution

This project is actively maintained and collaboratively developed. To contribute:
1. Clone the repository.
2. Create your feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.

---
*Created by [Naishika04](https://github.com/Naishika04)*
