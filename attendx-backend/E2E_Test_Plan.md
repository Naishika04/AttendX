# AttendX - Phase 8 E2E Test Checklist

## Step 2 - Happy Path Testing 🟢
- [ ] **Admin:** Register an admin account, create 3 classes (e.g., CS101, IT202, EC303).
- [ ] **Admin:** Update settings (GPS location, min attendance 75%).
- [ ] **Teacher 1:** Register for CS101 (Subject: DBMS), uploads valid face photo.
- [ ] **Teacher 2:** Register for CS101 (Subject: OS), uploads valid face photo.
- [ ] **Admin:** Log in, view Pending Teachers tab, and Approve both Teacher 1 and Teacher 2.
- [ ] **Student 1:** Register for CS101 with Roll `R001` and a valid face photo.
- [ ] **Student 2:** Register for CS101 with Roll `R002` and a valid face photo.
- [ ] **Teacher 1:** Logs in, navigates to Enroll Student, and enrolls `R001` and `R002`.
- [ ] **Teacher 2:** Logs in, navigates to Enroll Student, and enrolls `R001` and `R002`.
- [ ] **Teacher 1:** Navigates to Take Attendance. Uploads Selfie. Passes verify check.
- [ ] **Teacher 1:** Uploads a Class Photo containing Student 1 and Student 2. Saves session.
- [ ] **Teacher 2:** Navigates to Take Attendance. Verifies selfie. Uploads different Class Photo. Saves session.
- [ ] **Student 1:** Logs in. Dashboard shows both DBMS and OS subjects with correct attendance percentages calculated.
- [ ] **Student 2:** Logs in. Dashboard shows identically correct aggregations.

## Step 3 - Multi-Device Concurrency 💻📱
- [ ] **Device A (Admin):** Create a new class "Math404".
- [ ] **Device B (Teacher):** Register dynamically bound to "Math404".
- [ ] **Device A (Admin):** Instantly approve Teacher on Device A.
- [ ] **Device B (Teacher):** Successfully logs in without needing hard API restarts.
- [ ] **Device C (Student):** Register & log in.
- [ ] **Device B (Teacher):** Enrolls Device C's student.
- [ ] **Device C (Student):** Refresh dashboard -> Sees the newly enrolled subject instantly.
- [ ] **Device B (Teacher):** Executes Face Attendance workflow.
- [ ] **Device C (Student):** Refresh dashboard -> Attendance percentage updates automatically.

## Step 4 - Edge Case Testing ⚠️
These scenarios ensure the API gracefully deflects errors without crashing the server.
- [ ] **Holiday block:** Mark today as a Holiday in Admin dashboard. Teacher attempts to take attendance -> blocked.
- [ ] **Non-teaching day:** Teacher unchecks today's weekday in their profile. Attempts to take attendance -> blocked.
- [ ] **No faces detected:** Upload a landscape picture of a wall during Teacher Registration -> blocked (Backend handles via `extract_face_descriptor`).
- [ ] **Unrecognized faces:** Upload class photo of strangers -> recognized as 0 present, flags session as "Low Turnout".
- [ ] **Invalid enrollment:** Teacher tries to enroll Roll `XXXX` -> blocked with "Student not found".
- [ ] **Duplicate email:** Register redundant email -> blocked by Postgres Unique Constraint.
- [ ] **Missing file upload:** Try API register without passing a `photo` -> blocked via 422 Unprocessable Entity.
- [ ] **Empty classroom:** Teacher clicks "Take Attendance" but has 0 enrollments -> blocked with "No enrolled students with face descriptors".
- [ ] **Low turnout session actions:** Save vs Cancel -> Cancelled sessions strictly bypass `attendance` SQL insertion.
- [ ] **Invalid Password:** Normal 401 Unauthorized handling.
- [ ] **Login before Approval:** Teacher logs in immediately post-registration -> blocked with 403 "Pending approval".

## Step 5 - Face Recognition Accuracy Tuning 🧠
*This requires manual live tuning over the `0.5` cosine distance threshold.*
- [ ] **Good Lighting Auth:** Highly accurate cosine distances (~0.25 - 0.35).
- [ ] **Bad Lighting Auth:** Note if distance expands past `0.5` ceiling.
- [ ] **Group Angles:** Note if DeepFace misses faces that are heavily tilted or obscured. 
> *Suggested Action*: If accuracy falls below 80% on standard device cameras in production, open `app/services/face_service.py` and change the distance check from `0.5` to `0.55` or `0.6` to increase tolerance.

## Step 6 - Bug Resolution
- [ ] Document any console exceptions and retry isolated flows.
- [ ] Complete Phase 8.
