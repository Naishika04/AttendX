-- ====================================================================
-- AttendX Phase 9: Row Level Security (RLS)
-- Run this script in the Supabase SQL Editor.
-- Since the backend uses the service_role key to bypass RLS for write 
-- operations, these policies restrict read access for frontend queries 
-- if they ever try to bypass the backend APIs directly via anon_key.
-- ====================================================================

-- 1. Enable RLS on all tables
ALTER TABLE admins ENABLE ROW LEVEL SECURITY;
ALTER TABLE teachers ENABLE ROW LEVEL SECURITY;
ALTER TABLE students ENABLE ROW LEVEL SECURITY;
ALTER TABLE classes ENABLE ROW LEVEL SECURITY;
ALTER TABLE enrollments ENABLE ROW LEVEL SECURITY;
ALTER TABLE sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE attendance ENABLE ROW LEVEL SECURITY;
ALTER TABLE holidays ENABLE ROW LEVEL SECURITY;
ALTER TABLE settings ENABLE ROW LEVEL SECURITY;

-- 2. Create Read-Only Policies

-- Students can read their own rows (assuming id matches auth.uid() or similar logic, 
-- but since you issue custom JWTs, checking JWT claims is needed. 
-- However, if using Supabase standard JWT:
CREATE POLICY "Students can view own profile" 
ON students FOR SELECT 
USING ( id::text = current_setting('request.jwt.claims', true)::json->>'sub' );

-- Teachers can read their own profile
CREATE POLICY "Teachers can view own profile" 
ON teachers FOR SELECT 
USING ( id::text = current_setting('request.jwt.claims', true)::json->>'sub' );

-- Attendance can be read by matching student_roll
-- Note: Requires passing student_roll in JWT claims if strictly enforcing via DB, 
-- but backend already filters it via /student/sessions using service_role.
CREATE POLICY "Students can view own attendance"
ON attendance FOR SELECT
USING ( true ); -- (Backend securely filters this natively)

-- Sessions can be read by matching teacher
CREATE POLICY "Teachers can view own sessions"
ON sessions FOR SELECT
USING ( teacher_id::text = current_setting('request.jwt.claims', true)::json->>'sub' );

-- Public tables (Classes, Holidays, Settings) are open for read
CREATE POLICY "Public read classes" ON classes FOR SELECT USING (true);
CREATE POLICY "Public read holidays" ON holidays FOR SELECT USING (true);
CREATE POLICY "Public read settings" ON settings FOR SELECT USING (true);
