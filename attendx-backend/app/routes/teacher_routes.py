import uuid
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from app.database import get_supabase
from app.auth import get_teacher_user
from app.models.schemas import EnrollmentCreate, SessionCreate
from app.services.face_service import extract_all_faces, calculate_cosine_distance

FACE_MATCH_THRESHOLD = 0.32
TEACHER_FACE_THRESHOLD = 0.35

router = APIRouter(prefix="/teacher", tags=["Teacher Dashboard"])


@router.get("/profile")
async def get_profile(teacher: dict = Depends(get_teacher_user)):
    db = get_supabase()
    res = db.table("teachers").select("*, classes(name)").eq("id", teacher["user_id"]).execute()

    if not res.data:
        raise HTTPException(status_code=404, detail="Profile not found")

    return res.data[0]


@router.get("/students/search")
async def search_student(roll: str, teacher: dict = Depends(get_teacher_user)):
    db = get_supabase()
    res = db.table("students").select("name, roll_number, classes!inner(name)").eq("roll_number", roll).execute()

    if not res.data:
        raise HTTPException(status_code=404, detail="Student not found")

    student = res.data[0]

    return {
        "name": student["name"],
        "roll_number": student["roll_number"],
        "class_name": student["classes"]["name"] if "classes" in student else None
    }


@router.post("/enrollments")
async def enroll_student(data: EnrollmentCreate, teacher: dict = Depends(get_teacher_user)):
    db = get_supabase()

    student_res = db.table("students").select("name, roll_number, class_id").eq("roll_number", data.student_roll).execute()

    if not student_res.data:
        raise HTTPException(status_code=404, detail="Student not found")

    enr_res = (
        db.table("enrollments")
        .select("id")
        .eq("student_roll", data.student_roll)
        .eq("teacher_id", teacher["user_id"])
        .execute()
    )

    if enr_res.data:
        raise HTTPException(status_code=400, detail="Student already enrolled")

    teacher_db = db.table("teachers").select("subject, class_id").eq("id", teacher["user_id"]).execute()

    subj = teacher_db.data[0]["subject"]
    cls_id = teacher_db.data[0]["class_id"]

    res = db.table("enrollments").insert({
        "student_roll": data.student_roll,
        "teacher_id": teacher["user_id"],
        "subject": subj,
        "class_id": cls_id
    }).execute()

    if not res.data:
        raise HTTPException(status_code=500, detail="Failed to enroll student")

    return {
        "message": "Success",
        "student_name": student_res.data[0]["name"]
    }


@router.get("/enrollments")
async def get_enrolled_students(teacher: dict = Depends(get_teacher_user)):
    db = get_supabase()

    res = (
        db.table("enrollments")
        .select("id, student_roll, students(name, face_descriptor)")
        .eq("teacher_id", teacher["user_id"])
        .execute()
    )

    results = []

    for enr in res.data:
        s = enr.get("students")
        if not s:
            continue

        d = s.get("face_descriptor")
        has_face = True if d and len(d) > 0 else False

        results.append({
            "enrollment_id": enr["id"],
            "roll_number": enr["student_roll"],
            "name": s.get("name"),
            "has_face_descriptor": has_face
        })

    return results


@router.delete("/enrollments/{enrollment_id}")
async def remove_enrollment(enrollment_id: int, teacher: dict = Depends(get_teacher_user)):
    db = get_supabase()

    enr = (
        db.table("enrollments")
        .select("id")
        .eq("id", enrollment_id)
        .eq("teacher_id", teacher["user_id"])
        .execute()
    )

    if not enr.data:
        raise HTTPException(status_code=404, detail="Enrollment not found or access denied")

    db.table("enrollments").delete().eq("id", enrollment_id).execute()

    return {"message": "Success"}


@router.get("/attendance/can-take")
async def check_can_take_attendance(teacher: dict = Depends(get_teacher_user)):
    db = get_supabase()
    today_date = date.today()

    hol_res = db.table("holidays").select("reason").eq("date", today_date.isoformat()).execute()

    if hol_res.data:
        return {
            "can_take": False,
            "reason": hol_res.data[0]["reason"]
        }

    day_name = today_date.strftime("%A")
    t_res = db.table("teachers").select("teaching_days").eq("id", teacher["user_id"]).execute()

    days = t_res.data[0].get("teaching_days", [])

    if day_name not in days:
        return {
            "can_take": False,
            "reason": f"Today ({day_name}) is not one of your teaching days."
        }

    return {"can_take": True}


@router.post("/attendance/recognize")
async def recognize_attendance(
    photo: UploadFile = File(...),
    teacher: dict = Depends(get_teacher_user)
):
    db = get_supabase()

    teacher_res = (
        db.table("teachers")
        .select("face_descriptor")
        .eq("id", teacher["user_id"])
        .execute()
    )

    teacher_descriptor = None

    if teacher_res.data:
        teacher_descriptor = teacher_res.data[0].get("face_descriptor")

    enr_res = (
        db.table("enrollments")
        .select("student_roll")
        .eq("teacher_id", teacher["user_id"])
        .execute()
    )

    enrolled_rolls = [row["student_roll"] for row in enr_res.data]

    if not enrolled_rolls:
        raise HTTPException(
            status_code=400,
            detail="No students enrolled for this teacher. Enroll students first."
        )

    students_res = (
        db.table("students")
        .select("name, roll_number, face_descriptor")
        .in_("roll_number", enrolled_rolls)
        .execute()
    )

    enrolled_students = []
    missing_descriptor_rolls = []

    for s in students_res.data:
        if s.get("face_descriptor"):
            enrolled_students.append({
                "roll": s["roll_number"],
                "name": s["name"],
                "descriptor": s["face_descriptor"]
            })
        else:
            missing_descriptor_rolls.append(s["roll_number"])

    if not enrolled_students:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Students are enrolled, but none have face descriptors.",
                "enrolled_rolls": enrolled_rolls,
                "missing_descriptor_rolls": missing_descriptor_rolls
            }
        )

    photo_bytes = await photo.read()
    file_ext = photo.filename.split(".")[-1] if photo.filename and "." in photo.filename else "jpg"
    file_path = f"sessions/{uuid.uuid4()}.{file_ext}"

    db.storage.from_("teacher-photos").upload(
        file_path,
        photo_bytes,
        {"content-type": photo.content_type}
    )

    photo.file.seek(0)

    detected_faces = extract_all_faces(photo)

    if not detected_faces:
        raise HTTPException(status_code=400, detail="No faces detected in the class photo.")

    student_candidate_faces = detected_faces[:]
    ignored_teacher_faces = 0

    if teacher_descriptor and detected_faces:
        teacher_distances = []

        for idx, detected_desc in enumerate(detected_faces):
            dist = calculate_cosine_distance(detected_desc, teacher_descriptor)
            teacher_distances.append((dist, idx))

        teacher_distances.sort(key=lambda x: x[0])

        best_teacher_dist, teacher_face_index = teacher_distances[0]

        print("TEACHER FACE DISTANCES:", teacher_distances)

        if best_teacher_dist <= TEACHER_FACE_THRESHOLD:
            ignored_teacher_faces = 1
            student_candidate_faces = [
                face for idx, face in enumerate(detected_faces)
                if idx != teacher_face_index
            ]

    present_list = []
    unknown_faces = []
    matched_rolls = set()

    for detected_desc in student_candidate_faces:
        candidates = []

        for student in enrolled_students:
            dist = calculate_cosine_distance(detected_desc, student["descriptor"])
            candidates.append((dist, student))

        candidates.sort(key=lambda x: x[0])

        best_dist, best_match = candidates[0]
        second_best_dist = candidates[1][0] if len(candidates) > 1 else 1.0

        margin = second_best_dist - best_dist
        confidence = round(float(1 - best_dist), 4)

        is_safe_match = (
            best_dist <= FACE_MATCH_THRESHOLD
            and margin >= 0.08
            and best_match["roll"] not in matched_rolls
        )

        if is_safe_match:
            matched_rolls.add(best_match["roll"])
            present_list.append({
                "name": best_match["name"],
                "roll": best_match["roll"],
                "distance": round(float(best_dist), 4),
                "margin": round(float(margin), 4),
                "confidence": confidence
            })
        else:
            unknown_faces.append({
                "best_candidate": best_match["roll"],
                "distance": round(float(best_dist), 4),
                "margin": round(float(margin), 4),
                "confidence": confidence
            })

    absent_list = [
        s for s in enrolled_students
        if s["roll"] not in matched_rolls
    ]

    total = len(enrolled_students)
    present_count = len(present_list)
    pct = (present_count / total * 100) if total > 0 else 0

    sett = db.table("settings").select("min_students_pct").limit(1).execute()
    min_pct = sett.data[0].get("min_students_pct", 30) if sett.data else 30

    flagged = pct < min_pct

    return {
        "present_count": present_count,
        "absent_count": len(absent_list),
        "unknown_count": len(unknown_faces),
        "detected_faces": len(detected_faces),
        "student_candidate_faces": len(student_candidate_faces),
        "ignored_teacher_faces": ignored_teacher_faces,
        "total_enrolled": total,
        "percent_present": round(pct, 2),
        "flagged": flagged,
        "present": present_list,
        "absent": [{"name": s["name"], "roll": s["roll"]} for s in absent_list],
        "unknown": unknown_faces,
        "missing_descriptor_rolls": missing_descriptor_rolls
    }


@router.post("/sessions")
async def save_session(data: SessionCreate, teacher: dict = Depends(get_teacher_user)):
    db = get_supabase()

    teacher_db = (
        db.table("teachers")
        .select("name, subject, class_id")
        .eq("id", teacher["user_id"])
        .execute()
    )

    if not teacher_db.data:
        raise HTTPException(status_code=404, detail="Teacher not found")

    teacher_row = teacher_db.data[0]

    enr = (
        db.table("enrollments")
        .select("student_roll", count="exact")
        .eq("teacher_id", teacher["user_id"])
        .execute()
    )

    total_enrolled = enr.count if hasattr(enr, "count") else len(enr.data)

    new_sess = {
        "teacher_id": teacher["user_id"],
        "teacher_name": teacher_row["name"],
        "subject": teacher_row["subject"],
        "class_id": teacher_row["class_id"],
        "date": data.date.isoformat(),
        "status": data.status,
        "reason": data.reason,
        "total_enrolled": total_enrolled
    }

    sess_res = db.table("sessions").insert(new_sess).execute()

    if not sess_res.data:
        raise HTTPException(status_code=500, detail="Failed to save session")

    session_id = sess_res.data[0]["id"]

    if data.status == "saved":
        attendance_rows = []

        for enr_row in enr.data:
            roll = enr_row["student_roll"]
            st = "present" if roll in data.present_rolls else "absent"

            attendance_rows.append({
                "session_id": session_id,
                "student_roll": roll,
                "status": st
            })

        if attendance_rows:
            db.table("attendance").insert(attendance_rows).execute()

    return sess_res.data[0]

@router.get("/sessions")
async def get_session_history(teacher: dict = Depends(get_teacher_user)):
    db = get_supabase()

    sess_res = (
        db.table("sessions")
        .select("*")
        .eq("teacher_id", teacher["user_id"])
        .order("date", desc=True)
        .execute()
    )

    out = []

    for s in sess_res.data:
        att_res = (
            db.table("attendance")
            .select("student_roll, status")
            .eq("session_id", s["id"])
            .execute()
        )

        rolls = [a["student_roll"] for a in att_res.data]

        students_map = {}
        if rolls:
            students_res = (
                db.table("students")
                .select("roll_number, name")
                .in_("roll_number", rolls)
                .execute()
            )

            students_map = {
                st["roll_number"]: st["name"]
                for st in students_res.data
            }

        present = []
        absent = []

        for a in att_res.data:
            item = {
                "roll": a["student_roll"],
                "name": students_map.get(a["student_roll"], "Unknown")
            }

            if a["status"] == "present":
                present.append(item)
            else:
                absent.append(item)

        total = s.get("total_enrolled", len(att_res.data))
        present_count = len(present)
        pct = (present_count / total * 100) if total > 0 else 0

        s_cpy = dict(s)
        s_cpy["present_count"] = present_count
        s_cpy["absent_count"] = len(absent)
        s_cpy["percent_present"] = round(pct, 2)
        s_cpy["present_students"] = present
        s_cpy["absent_students"] = absent

        out.append(s_cpy)

    return out