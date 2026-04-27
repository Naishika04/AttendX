-- ============================================================
-- AttendX Phase 1 — Complete Database Setup
-- Run each section ONE AT A TIME in the Supabase SQL Editor
-- ============================================================

-- ============================================================
-- STEP 1: Storage Buckets
-- ============================================================
-- Create teacher-photos bucket if it doesn't exist
INSERT INTO storage.buckets (id, name, public)
VALUES ('teacher-photos', 'teacher-photos', true)
ON CONFLICT (id) DO NOTHING;

-- Create student-photos bucket if it doesn't exist
INSERT INTO storage.buckets (id, name, public)
VALUES ('student-photos', 'student-photos', true)
ON CONFLICT (id) DO NOTHING;

-- Disable RLS to allow public uploads for now (Phase 7 will fix this)
CREATE POLICY "Public Access" ON storage.objects FOR ALL USING (true);


-- ============================================================
-- STEP 2: Settings Table
-- ============================================================
CREATE TABLE IF NOT EXISTS settings (
  id               SERIAL PRIMARY KEY,
  min_attendance   INTEGER NOT NULL DEFAULT 75,
  min_students_pct INTEGER NOT NULL DEFAULT 30,
  college_radius   INTEGER NOT NULL DEFAULT 300,   -- metres
  lat              DOUBLE PRECISION,               -- college GPS latitude
  lng              DOUBLE PRECISION,               -- college GPS longitude
  created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Only one row should ever exist (enforced by application logic / trigger)
INSERT INTO settings (min_attendance, min_students_pct, college_radius, lat, lng)
VALUES (75, 30, 300, NULL, NULL);


-- ============================================================
-- STEP 3: Classes Table
-- ============================================================
CREATE TABLE IF NOT EXISTS classes (
  id         SERIAL PRIMARY KEY,
  name       TEXT NOT NULL UNIQUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- STEP 4: Admins Table
-- ============================================================
CREATE TABLE IF NOT EXISTS admins (
  id            SERIAL PRIMARY KEY,
  name          TEXT NOT NULL,
  email         TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  college_name  TEXT NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Default admin row (password_hash will be replaced in Phase 3 backend)
INSERT INTO admins (name, email, password_hash, college_name)
VALUES ('Admin', 'admin@attendx.com', 'PLACEHOLDER_HASH', 'My College');


-- ============================================================
-- STEP 5: Teachers Table
-- ============================================================
CREATE TABLE IF NOT EXISTS teachers (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name            TEXT NOT NULL,
  email           TEXT NOT NULL UNIQUE,
  password_hash   TEXT NOT NULL,
  class_id        INTEGER REFERENCES classes(id) ON DELETE SET NULL,
  subject         TEXT NOT NULL,
  teaching_days   TEXT[]  NOT NULL DEFAULT '{}',        -- e.g. {'Monday','Wednesday'}
  photo_url       TEXT,
  face_descriptor DOUBLE PRECISION[],                   -- 512-element array
  status          TEXT NOT NULL DEFAULT 'pending'
                  CHECK (status IN ('pending', 'approved', 'rejected')),
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- STEP 6: Students Table
-- ============================================================
CREATE TABLE IF NOT EXISTS students (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name            TEXT NOT NULL,
  email           TEXT NOT NULL UNIQUE,
  password_hash   TEXT NOT NULL,
  roll_number     TEXT NOT NULL UNIQUE,
  class_id        INTEGER REFERENCES classes(id) ON DELETE SET NULL,
  photo_url       TEXT,
  face_descriptor DOUBLE PRECISION[],                   -- 512-element array
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- STEP 7: Enrollments Table
-- ============================================================
CREATE TABLE IF NOT EXISTS enrollments (
  id           SERIAL PRIMARY KEY,
  student_roll TEXT NOT NULL REFERENCES students(roll_number) ON DELETE CASCADE,
  teacher_id   UUID NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
  subject      TEXT NOT NULL,
  class_id     INTEGER REFERENCES classes(id) ON DELETE SET NULL,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  -- A teacher can only enroll a student once per subject
  CONSTRAINT uq_enrollment_student_teacher UNIQUE (student_roll, teacher_id)
);


-- ============================================================
-- STEP 8: Sessions Table
-- ============================================================
CREATE TABLE IF NOT EXISTS sessions (
  id             SERIAL PRIMARY KEY,
  teacher_id     UUID NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
  teacher_name   TEXT NOT NULL,
  subject        TEXT NOT NULL,
  class_id       INTEGER REFERENCES classes(id) ON DELETE SET NULL,
  date           DATE NOT NULL,
  status         TEXT NOT NULL DEFAULT 'saved'
                 CHECK (status IN ('saved', 'cancelled')),
  reason         TEXT,                                  -- filled when status = 'cancelled'
  total_enrolled INTEGER NOT NULL DEFAULT 0,
  created_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- STEP 9: Attendance Table
-- ============================================================
CREATE TABLE IF NOT EXISTS attendance (
  id           SERIAL PRIMARY KEY,
  session_id   INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  student_roll TEXT NOT NULL,
  status       TEXT NOT NULL CHECK (status IN ('present', 'absent')),
  created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  -- One record per student per session
  CONSTRAINT uq_attendance_session_student UNIQUE (session_id, student_roll)
);


-- ============================================================
-- STEP 10: Holidays Table
-- ============================================================
CREATE TABLE IF NOT EXISTS holidays (
  id         SERIAL PRIMARY KEY,
  date       DATE NOT NULL UNIQUE,
  reason     TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- ============================================================
-- STEP 12: Disable RLS on all tables (re-enable later in Phase 7)
-- ============================================================
ALTER TABLE settings    DISABLE ROW LEVEL SECURITY;
ALTER TABLE classes     DISABLE ROW LEVEL SECURITY;
ALTER TABLE admins      DISABLE ROW LEVEL SECURITY;
ALTER TABLE teachers    DISABLE ROW LEVEL SECURITY;
ALTER TABLE students    DISABLE ROW LEVEL SECURITY;
ALTER TABLE enrollments DISABLE ROW LEVEL SECURITY;
ALTER TABLE sessions    DISABLE ROW LEVEL SECURITY;
ALTER TABLE attendance  DISABLE ROW LEVEL SECURITY;
ALTER TABLE holidays    DISABLE ROW LEVEL SECURITY;

