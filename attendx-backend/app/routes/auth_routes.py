import uuid
import json
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Request
from io import BytesIO
from PIL import Image
from app.database import get_supabase
from app.auth import hash_password, verify_password, create_access_token
from app.models.schemas import AdminRegister, LoginRequest, TokenResponse
from app.services.face_service import extract_face_descriptor
from app.limiter import limiter

router = APIRouter(prefix="/auth", tags=["Authentication"])


def compress_image(upload_file: UploadFile) -> bytes:
    img = Image.open(upload_file.file)

    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    img.thumbnail((1024, 1024), Image.Resampling.LANCZOS)

    buf = BytesIO()
    img.save(buf, format="JPEG", quality=85)

    upload_file.file.seek(0)

    return buf.getvalue()


def validate_face_descriptor(face_descriptor, user_type: str):
    if not face_descriptor:
        raise HTTPException(
            status_code=400,
            detail=f"No clear face detected in {user_type} photo."
        )

    if len(face_descriptor) < 100:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid face encoding generated for {user_type}."
        )


# ===========================================================================
# ADMIN ENDPOINTS
# ===========================================================================

@router.post("/admin/register", response_model=TokenResponse)
async def register_admin(data: AdminRegister):
    db = get_supabase()

    res = db.table("admins").select("id").eq("email", data.email).execute()

    if res.data:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed = hash_password(data.password)

    new_admin = {
        "name": data.name,
        "email": data.email,
        "password_hash": hashed,
        "college_name": data.college_name
    }

    insert_res = db.table("admins").insert(new_admin).execute()

    if not insert_res.data:
        raise HTTPException(status_code=500, detail="Registration failed")

    admin = insert_res.data[0]

    token = create_access_token(user_id=admin["id"], role="admin")

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": admin["id"],
            "role": "admin",
            "name": admin["name"],
            "email": admin["email"]
        }
    }


@router.post("/admin/login", response_model=TokenResponse)
@limiter.limit("5/15minute")
async def login_admin(request: Request, data: LoginRequest):
    db = get_supabase()

    res = db.table("admins").select("*").eq("email", data.email).execute()

    if not res.data:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    admin = res.data[0]

    if not verify_password(data.password, admin["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(user_id=admin["id"], role="admin")

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": admin["id"],
            "role": "admin",
            "name": admin["name"],
            "email": admin["email"]
        }
    }


# ===========================================================================
# TEACHER ENDPOINTS
# ===========================================================================

@router.post("/teacher/register")
async def register_teacher(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    class_id: int = Form(...),
    subject: str = Form(...),
    teaching_days: str = Form(...),
    photo: UploadFile = File(...)
):
    db = get_supabase()

    res = db.table("teachers").select("id").eq("email", email).execute()

    if res.data:
        raise HTTPException(status_code=400, detail="Email already registered")

    class_res = db.table("classes").select("id").eq("id", class_id).execute()

    if not class_res.data:
        raise HTTPException(status_code=400, detail="Class ID not found")

    try:
        if "[" in teaching_days:
            days_list = json.loads(teaching_days)
        else:
            days_list = teaching_days.split()
    except Exception:
        days_list = teaching_days.split()

    face_descriptor = extract_face_descriptor(photo)
    validate_face_descriptor(face_descriptor, "teacher")

    photo_bytes = compress_image(photo)
    file_path = f"{uuid.uuid4()}.jpg"

    db.storage.from_("teacher-photos").upload(
        file_path,
        photo_bytes,
        {"content-type": "image/jpeg"}
    )

    photo_url = db.storage.from_("teacher-photos").get_public_url(file_path)

    hashed = hash_password(password)

    new_teacher = {
        "name": name,
        "email": email,
        "password_hash": hashed,
        "class_id": class_id,
        "subject": subject,
        "teaching_days": days_list,
        "photo_url": photo_url,
        "face_descriptor": face_descriptor,
        "status": "pending"
    }

    insert_res = db.table("teachers").insert(new_teacher).execute()

    if not insert_res.data:
        raise HTTPException(status_code=500, detail="Failed to register teacher")

    return {
        "message": "Registration successful. Approval is pending."
    }


@router.post("/teacher/login", response_model=TokenResponse)
@limiter.limit("5/15minute")
async def login_teacher(request: Request, data: LoginRequest):
    db = get_supabase()

    res = db.table("teachers").select("*").eq("email", data.email).execute()

    if not res.data:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    teacher = res.data[0]

    if teacher["status"] == "pending":
        raise HTTPException(status_code=403, detail="Account pending approval")

    if teacher["status"] == "rejected":
        raise HTTPException(status_code=403, detail="Account rejected. Contact admin.")

    if not verify_password(data.password, teacher["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(user_id=teacher["id"], role="teacher")

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": teacher["id"],
            "role": "teacher",
            "name": teacher["name"],
            "email": teacher["email"]
        }
    }


# ===========================================================================
# STUDENT ENDPOINTS
# ===========================================================================

@router.post("/student/register", response_model=TokenResponse)
async def register_student(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    roll_number: str = Form(...),
    class_id: int = Form(...),
    photo: UploadFile = File(...)
):
    db = get_supabase()

    res_email = db.table("students").select("id").eq("email", email).execute()

    if res_email.data:
        raise HTTPException(status_code=400, detail="Email already registered")

    res_roll = db.table("students").select("id").eq("roll_number", roll_number).execute()

    if res_roll.data:
        raise HTTPException(status_code=400, detail="Roll number already registered")

    class_res = db.table("classes").select("id").eq("id", class_id).execute()

    if not class_res.data:
        raise HTTPException(status_code=400, detail="Class ID not found")

    face_descriptor = extract_face_descriptor(photo)
    validate_face_descriptor(face_descriptor, "student")

    photo_bytes = compress_image(photo)
    file_path = f"{uuid.uuid4()}.jpg"

    db.storage.from_("student-photos").upload(
        file_path,
        photo_bytes,
        {"content-type": "image/jpeg"}
    )

    photo_url = db.storage.from_("student-photos").get_public_url(file_path)

    hashed = hash_password(password)

    new_student = {
        "name": name,
        "email": email,
        "password_hash": hashed,
        "roll_number": roll_number,
        "class_id": class_id,
        "photo_url": photo_url,
        "face_descriptor": face_descriptor
    }

    insert_res = db.table("students").insert(new_student).execute()

    if not insert_res.data:
        raise HTTPException(status_code=500, detail="Failed to register student")

    student = insert_res.data[0]

    token = create_access_token(user_id=student["id"], role="student")

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": student["id"],
            "role": "student",
            "roll": student["roll_number"],
            "name": student["name"]
        }
    }


@router.post("/student/login", response_model=TokenResponse)
@limiter.limit("5/15minute")
async def login_student(request: Request, data: LoginRequest):
    db = get_supabase()

    res = db.table("students").select("*").eq("email", data.email).execute()

    if not res.data:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    student = res.data[0]

    if not verify_password(data.password, student["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token(user_id=student["id"], role="student")

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": student["id"],
            "role": "student",
            "roll": student["roll_number"],
            "name": student["name"]
        }
    }


# ===========================================================================
# TEST PROTECTED ROUTE
# ===========================================================================

from app.auth import get_current_user

@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    return {
        "status": "success",
        "user": user
    }