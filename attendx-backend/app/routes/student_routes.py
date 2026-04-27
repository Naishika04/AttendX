from fastapi import APIRouter, Depends, HTTPException
from app.database import get_supabase
from app.auth import get_student_user

router = APIRouter(prefix="/student", tags=["Student Portal"])

def get_student_roll(db, student_id: str) -> str:
    res = db.table("students").select("roll_number").eq("id", student_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Student record not found")
    return res.data[0]["roll_number"]

@router.get("/profile")
async def get_profile(student: dict = Depends(get_student_user)):
    db = get_supabase()
    res = db.table("students").select("*, classes(name)").eq("id", student["user_id"]).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Profile not found")
    return res.data[0]

@router.get("/subjects")
async def get_enrolled_subjects(student: dict = Depends(get_student_user)):
    db = get_supabase()
    roll = get_student_roll(db, student["user_id"])
    
    enr_res = db.table("enrollments").select("teacher_id, subject, teachers(name)").eq("student_roll", roll).execute()
    
    subjects = []
    for enr in enr_res.data:
        t_id = enr["teacher_id"]
        subj = enr["subject"]
        t_name = enr.get("teachers", {}).get("name") if enr.get("teachers") else "Unknown"

        # Fetch saved sessions for this specific class subject/teacher
        sessions_res = db.table("sessions").select("id").eq("teacher_id", t_id).eq("subject", subj).eq("status", "saved").execute()
        
        session_ids = [s["id"] for s in sessions_res.data]
        total_sessions = len(session_ids)
        present_count = 0
        
        if total_sessions > 0:
            # We can use in_ since session_ids > 0
            att_res = db.table("attendance").select("status") \
                .in_("session_id", session_ids) \
                .eq("student_roll", roll) \
                .eq("status", "present").execute()
                
            present_count = len(att_res.data) if att_res.data else 0

        pct = (present_count / total_sessions * 100) if total_sessions > 0 else 0
        subjects.append({
            "subject": subj,
            "teacher_name": t_name,
            "total_sessions": total_sessions,
            "present_count": present_count,
            "percentage": round(pct, 2)
        })

    # Sort alphabetically by subject name
    subjects.sort(key=lambda x: x["subject"])
    return subjects

@router.get("/attendance/overall")
async def get_overall_attendance(student: dict = Depends(get_student_user)):
    # Calculate across all subjects
    # Reuse subject fetch logic
    subjects = await get_enrolled_subjects(student=student)
    
    total_sessions = sum(s["total_sessions"] for s in subjects)
    total_present = sum(s["present_count"] for s in subjects)
    
    overall_pct = (total_present / total_sessions * 100) if total_sessions > 0 else 0
    overall_pct = round(overall_pct, 2)
    
    db = get_supabase()
    sett = db.table("settings").select("min_attendance").limit(1).execute()
    min_attendance = sett.data[0].get("min_attendance", 75) if sett.data else 75
    
    below_threshold = overall_pct < min_attendance
    
    return {
        "overall_percentage": overall_pct,
        "total_sessions": total_sessions,
        "total_present": total_present,
        "below_threshold": below_threshold,
        "min_attendance_required": min_attendance
    }

@router.get("/sessions")
async def get_session_history(student: dict = Depends(get_student_user)):
    db = get_supabase()
    roll = get_student_roll(db, student["user_id"])
    
    enr_res = db.table("enrollments").select("teacher_id, subject, teachers(name)").eq("student_roll", roll).execute()
    
    # Store combinations enrolled in
    teacher_map = {(e["teacher_id"], e["subject"]): e for e in enr_res.data}
    
    if not teacher_map:
        return []

    t_ids = list(set(e["teacher_id"] for e in enr_res.data))
    
    # Fetch all sessions by these teachers
    sess_res = db.table("sessions").select("id, teacher_id, teacher_name, subject, date, status").in_("teacher_id", t_ids).order("date", desc=True).execute()

    enrolled_sessions = [s for s in sess_res.data if (s["teacher_id"], s["subject"]) in teacher_map]
    
    if not enrolled_sessions:
        return []

    # Fetch all attendance records for this student overall (faster than chunking IN query)
    all_att = db.table("attendance").select("session_id, status").eq("student_roll", roll).execute()
    att_map = {a["session_id"]: a["status"] for a in all_att.data}

    history = []
    for s in enrolled_sessions:
        if s["status"] == "cancelled":
            att_status = "cancelled"
        else:
            att_status = att_map.get(s["id"], "absent") 
            
        history.append({
            "session_id": s["id"],
            "subject": s["subject"],
            "teacher_name": s["teacher_name"],
            "date": s["date"],
            "attendance_status": att_status
        })

    return history

@router.get("/subjects/{subject}/sessions")
async def get_subject_session_history(subject: str, student: dict = Depends(get_student_user)):
    # Reuse overall history and filter by subject
    # Or write a specific query for performance. Given it's a student dashboard, filtering in python is fast enough.
    all_history = await get_session_history(student=student)
    filtered = [s for s in all_history if s["subject"].lower() == subject.lower()]
    return filtered
