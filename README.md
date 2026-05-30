AttendX

AttendX is a web-based attendance management system that uses facial recognition technology to automate classroom attendance. The platform provides dedicated dashboards for Administrators, Teachers, and Students, enabling institutions to manage attendance records efficiently while reducing the effort and errors associated with manual attendance tracking.

The application is built using FastAPI, Supabase PostgreSQL, Supabase Storage, and a lightweight frontend developed with HTML, CSS, and JavaScript.

---

Overview

Traditional attendance systems require teachers to manually mark attendance, which can be time-consuming and prone to errors. AttendX streamlines this process by allowing students to register their facial data and enabling teachers to automatically identify enrolled students from classroom photographs.

The system maintains attendance records, tracks attendance percentages, and provides visibility into attendance performance through role-specific dashboards.

---

Features

Administrator Features

Administrators have complete control over system configuration and user management.

Capabilities

* Create and manage classes
* Approve teacher registrations
* Remove teacher accounts
* Monitor platform statistics
* Configure attendance settings
* Manage holidays and attendance restrictions

---

Teacher Features

Teachers can manage student enrollment and attendance activities.

Capabilities

* Register and maintain teacher profiles
* Enroll students using roll numbers
* Conduct attendance sessions using classroom photographs
* Review attendance history
* View present and absent students
* Track attendance percentages
* Monitor class attendance performance

---

Student Features

Students can track their attendance information through a dedicated dashboard.

Capabilities

* Register with profile information and facial image
* View overall attendance percentage
* View subject-wise attendance records
* Review attendance history
* Monitor attendance performance across classes

---

Facial Recognition Attendance

AttendX uses facial recognition to identify enrolled students and automate attendance marking.

Student Registration

When a student registers:

1. A facial image is uploaded.
2. A facial descriptor is generated from the image.
3. The descriptor is stored in the database.
4. The original image is stored securely in Supabase Storage.

The facial descriptor serves as the student's biometric identifier during attendance recognition.

---

Teacher Registration

Teachers also register with a facial image.

Teacher facial descriptors are stored separately and are later used to ensure that teachers are not mistakenly identified as students during attendance recognition.

---

Attendance Recognition Workflow

When a teacher conducts attendance:

1. A classroom photograph is uploaded.
2. Faces are detected from the image.
3. The teacher face is excluded from recognition.
4. Remaining faces are compared against enrolled student facial descriptors.
5. Matching students are identified.
6. Attendance results are generated.

Students are classified into three categories:

Present Students

Students successfully matched to enrolled facial descriptors.

Absent Students

Enrolled students who were not identified in the classroom photograph.

Unknown Faces

Faces detected in the image that could not be confidently matched to any enrolled student.

---

Attendance Management

Each attendance run generates an attendance session.

Teachers can review:

* Attendance percentage
* Present count
* Absent count
* Session history
* Absent student details

The system maintains historical attendance records for future review and reporting.

---

Attendance Analytics

AttendX automatically calculates attendance statistics to help users understand attendance trends.

Teacher Dashboard Metrics

* Total attendance sessions
* Session attendance percentage
* Present students
* Absent students
* Low attendance sessions

Student Dashboard Metrics

* Overall attendance percentage
* Subject-wise attendance percentage
* Total attended sessions
* Missed sessions
* Attendance history

---

False Positive Prevention

To improve recognition accuracy, AttendX implements several safeguards:

* Teacher face exclusion
* Facial similarity threshold validation
* Confidence-based matching
* Unknown face classification
* Duplicate attendance prevention

These measures help reduce incorrect attendance marking.

---

Technology Stack

Frontend

* HTML5
* CSS3
* JavaScript

Backend

* Python
* FastAPI
* Uvicorn

Database

* Supabase PostgreSQL

Storage

* Supabase Storage

Authentication

* JWT Authentication

Facial Recognition

* Python-based facial recognition services
* Descriptor-based facial matching

---

System Architecture

Student Registration
        │
        ▼
Face Descriptor Extraction
        │
        ▼
Database Storage
        │
        ▼
Teacher Uploads Classroom Photo
        │
        ▼
Face Detection
        │
        ▼
Teacher Face Removal
        │
        ▼
Student Recognition
        │
        ▼
Attendance Classification
        │
        ▼
Attendance Session Creation
        │
        ▼
Dashboard Reporting

---

Project Structure

AttendX/
├── attendx-backend/
│   ├── app/
│   │   ├── routes/
│   │   │   ├── admin_routes.py
│   │   │   ├── auth_routes.py
│   │   │   ├── teacher_routes.py
│   │   │   └── student_routes.py
│   │   ├── services/
│   │   │   └── face_service.py
│   │   ├── models/
│   │   ├── auth.py
│   │   └── database.py
│   ├── main.py
│   ├── requirements.txt
│   └── .env
│
├── frontend/
│   ├── index.html
│   └── api.js
│
└── supabase/
    ├── phase1_setup.sql
    └── phase9_rls.sql

---

Database Overview

Core Tables

* admins
* teachers
* students
* classes
* enrollments
* attendance
* sessions
* holidays
* settings

Storage Buckets

* student-photos
* teacher-photos

---

Security Features

* JWT-based authentication
* Role-based authorization
* Protected API endpoints
* Teacher approval workflow
* Teacher face exclusion
* Attendance validation checks
* Supabase Row-Level Security support

---

Setup Instructions

Database Setup

1. Create a Supabase project.
2. Open the SQL Editor.
3. Execute:

supabase/phase1_setup.sql
supabase/phase9_rls.sql

4. Create storage buckets:

student-photos
teacher-photos

5. Obtain:

SUPABASE_URL
SUPABASE_SERVICE_ROLE_KEY

---

Backend Setup

Navigate to backend directory:

cd attendx-backend

Create virtual environment:

python -m venv venv

Activate environment:

Windows

venv\Scripts\activate

macOS/Linux

source venv/bin/activate

Install dependencies:

pip install -r requirements.txt

Create ".env":

SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key

Start backend:

python -m uvicorn main:app --reload --port 8000

---

Frontend Setup

Navigate to frontend directory:

cd frontend

Run a local server:

npx serve .

or

python -m http.server 3000

Open:

http://localhost:3000

---

Current Limitations

* Recognition quality depends on image quality.
* Poor lighting may affect recognition accuracy.
* Extreme face angles may reduce matching confidence.
* Large classrooms may require multiple attendance captures.
* Students must register using a clear facial image.

---

Future Improvements

* Attendance correction workflow
* Real-time webcam attendance
* Attendance export and reporting
* Mobile application support
* Enhanced attendance analytics
* Face quality validation during registration
* Liveness detection and anti-spoofing measures

---

Contribution

Contributions are welcome.

1. Fork the repository.
2. Create a feature branch.

git checkout -b feature/my-feature

3. Commit your changes.

git commit -m "Add new feature"

4. Push your branch.

git push origin feature/my-feature

5. Open a Pull Request.

---

AttendX aims to provide a practical, accurate, and user-friendly attendance management solution for modern educational institutions.