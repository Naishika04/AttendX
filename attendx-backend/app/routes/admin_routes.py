from fastapi import APIRouter, Depends, HTTPException, status
from app.database import get_supabase
from app.auth import get_admin_user
from app.models.schemas import ClassCreate, HolidayCreate, SettingsUpdate

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])

# ===========================================================================
# TEACHERS MANAGEMENT
# ===========================================================================

@router.get("/teachers/pending")
async def get_pending_teachers(admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    res = db.table("teachers").select("*, classes(name)").eq("status", "pending").execute()
    return res.data

@router.get("/teachers")
async def get_all_teachers(admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    res = db.table("teachers").select("*, classes(name)").execute()
    return res.data

@router.patch("/teachers/{teacher_id}/approve")
async def approve_teacher(teacher_id: str, admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    res = db.table("teachers").update({"status": "approved"}).eq("id", teacher_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Teacher not found")
    return res.data[0]

@router.patch("/teachers/{teacher_id}/reject")
async def reject_teacher(teacher_id: str, admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    res = db.table("teachers").update({"status": "rejected"}).eq("id", teacher_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Teacher not found")
    return res.data[0]

@router.delete("/teachers/{teacher_id}")
async def delete_teacher(teacher_id: str, admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    res = db.table("teachers").delete().eq("id", teacher_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Teacher not found")
    return {"message": "Teacher removed successfully"}

# ===========================================================================
# CLASSES MANAGEMENT
# ===========================================================================

@router.post("/classes")
async def create_class(data: ClassCreate, admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    
    # Check if exists
    existing = db.table("classes").select("id").eq("name", data.name).execute()
    if existing.data:
        raise HTTPException(status_code=400, detail="Class name already exists")
        
    res = db.table("classes").insert({"name": data.name}).execute()
    if not res.data:
        raise HTTPException(status_code=500, detail="Failed to create class")
    return res.data[0]

@router.get("/classes")
async def get_all_classes():
    # Public route, as teachers/students need to select a class during registration
    db = get_supabase()
    res = db.table("classes").select("*").order("name").execute()
    return res.data

@router.delete("/classes/{class_id}")
async def delete_class(class_id: int, admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    
    # Check if used by teachers
    teachers = db.table("teachers").select("id").eq("class_id", class_id).limit(1).execute()
    if teachers.data:
        raise HTTPException(status_code=400, detail="Cannot delete class because it has teachers.")
        
    # Check if used by students
    students = db.table("students").select("id").eq("class_id", class_id).limit(1).execute()
    if students.data:
        raise HTTPException(status_code=400, detail="Cannot delete class because it has students.")
        
    res = db.table("classes").delete().eq("id", class_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Class not found")
    return {"message": "Class deleted successfully"}

# ===========================================================================
# HOLIDAYS MANAGEMENT
# ===========================================================================

@router.post("/holidays")
async def mark_holiday(data: HolidayCreate, admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    # Serialize date
    date_str = data.date.isoformat()
    
    # Check unique date
    existing = db.table("holidays").select("id").eq("date", date_str).execute()
    if existing.data:
        raise HTTPException(status_code=400, detail="Holiday already marked for this date")
        
    res = db.table("holidays").insert({"date": date_str, "reason": data.reason}).execute()
    if not res.data:
        raise HTTPException(status_code=500, detail="Failed to mark holiday")
    return res.data[0]

@router.get("/holidays")
async def get_all_holidays():
    # Public/unprotected so anyone can check holidays
    db = get_supabase()
    res = db.table("holidays").select("*").order("date").execute()
    return res.data

@router.delete("/holidays/{holiday_id}")
async def delete_holiday(holiday_id: int, admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    res = db.table("holidays").delete().eq("id", holiday_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Holiday not found")
    return {"message": "Holiday deleted successfully"}

# ===========================================================================
# SETTINGS MANAGEMENT
# ===========================================================================

@router.get("/settings")
async def get_settings():
    db = get_supabase()
    res = db.table("settings").select("*").limit(1).execute()
    if res.data:
        return res.data[0]
    return {}

@router.patch("/settings")
async def update_settings(data: SettingsUpdate, admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    
    # Update only fields provided
    update_data = {k: v for k, v in data.model_dump().items() if v is not None}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields provided to update")
        
    res = db.table("settings").update(update_data).eq("id", 1).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Settings row not found")
    return res.data[0]

# ===========================================================================
# STUDENTS & STATS
# ===========================================================================

@router.get("/students")
async def get_all_students(admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    res = db.table("students").select("*, classes(name)").execute()
    return res.data

@router.get("/stats")
async def get_admin_dashboard_stats(admin: dict = Depends(get_admin_user)):
    db = get_supabase()
    
    # The Supabase Python client handles count="exact" nicely
    # total classes
    classes_res = db.table("classes").select("id", count="exact").execute()
    
    # total approved teachers
    teachers_approved = db.table("teachers").select("id", count="exact").eq("status", "approved").execute()
    
    # pending teachers
    teachers_pending = db.table("teachers").select("id", count="exact").eq("status", "pending").execute()
    
    # total students
    students_res = db.table("students").select("id", count="exact").execute()
    
    # saved vs cancelled sessions
    sessions_saved = db.table("sessions").select("id", count="exact").eq("status", "saved").execute()
    sessions_cancelled = db.table("sessions").select("id", count="exact").eq("status", "cancelled").execute()
    
    return {
        "total_classes": classes_res.count if hasattr(classes_res, 'count') else len(classes_res.data),
        "total_approved_teachers": teachers_approved.count if hasattr(teachers_approved, 'count') else len(teachers_approved.data),
        "total_pending_teachers": teachers_pending.count if hasattr(teachers_pending, 'count') else len(teachers_pending.data),
        "total_students": students_res.count if hasattr(students_res, 'count') else len(students_res.data),
        "total_saved_sessions": sessions_saved.count if hasattr(sessions_saved, 'count') else len(sessions_saved.data),
        "total_cancelled_sessions": sessions_cancelled.count if hasattr(sessions_cancelled, 'count') else len(sessions_cancelled.data)
    }
