from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import date

# --- Admins ---
class AdminRegister(BaseModel):
    name: str
    email: EmailStr
    password: str
    college_name: str

# --- Login base for all ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

# --- Token Response ---
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

# --- Phase 4 Admin Models ---
class ClassCreate(BaseModel):
    name: str

class HolidayCreate(BaseModel):
    date: date
    reason: str

class SettingsUpdate(BaseModel):
    min_attendance: Optional[int] = None
    min_students_pct: Optional[int] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    college_radius: Optional[int] = None

# --- Phase 5 Teacher Models ---
class EnrollmentCreate(BaseModel):
    student_roll: str

class VerifySelfieResponse(BaseModel):
    success: bool
    message: str
    verification_token: Optional[str] = None

class SessionCreate(BaseModel):
    subject: str
    class_id: int
    date: date
    status: str
    reason: Optional[str] = None
    present_rolls: List[str]
    
class RecognizedStudent(BaseModel):
    name: str
    roll: str
    distance: float
    confidence: float

class UnknownFace(BaseModel):
    distance: float
    confidence: float

class RecognitionResponse(BaseModel):
    present_count: int
    absent_count: int
    unknown_count: int
    detected_faces: int
    total_enrolled: int
    percent_present: float
    flagged: bool
    present: List[RecognizedStudent]
    absent: List[dict]
    unknown: List[UnknownFace]

