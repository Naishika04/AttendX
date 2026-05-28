import os
import shutil
import uuid
import tempfile
from fastapi import UploadFile, HTTPException, status
from io import BytesIO
from PIL import Image

def compress_upload_file(upload_file: UploadFile) -> BytesIO:
    """Read the UploadFile, scale to max 1024x1024 via LANCZOS, and return BytesIO"""
    upload_file.file.seek(0)
    img = Image.open(upload_file.file)
    if img.mode in ("RGBA", "P"): img = img.convert("RGB")
    img.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=85)
    buf.seek(0)
    upload_file.file.seek(0)
    return buf

def extract_face_descriptor(upload_file: UploadFile) -> list[float]:
    """
    Saves UploadFile to a temp file, runs DeepFace Facenet512,
    and returns 512-dim embedding.
    Raises HTTPException 400 if no face detected.
    """
    # Lazy import to prevent server startup crash if TensorFlow DLLs fail on Windows
    try:
        from deepface import DeepFace
        DEEPFACE_AVAILABLE = True
    except ImportError as exc:
        print(f"[Warning] DeepFace/TensorFlow failed to load: {exc}")
        print("[Warning] Using fallback dummy face descriptor for development/testing.")
        DEEPFACE_AVAILABLE = False

    _, ext = os.path.splitext(upload_file.filename or "")
    if not ext:
        ext = ".jpg"
    
    temp_filename = f"headshot_{uuid.uuid4()}{ext}"
    temp_path = os.path.join(tempfile.gettempdir(), temp_filename)
    
    try:
        # Save temporary file, compressed
        compressed_buf = compress_upload_file(upload_file)
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(compressed_buf, buffer)
            
        # Extract face descriptor using Facenet512
        if not DEEPFACE_AVAILABLE:
            # Fallback for systems where TensorFlow fails to initialize natively
            raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="DeepFace/TensorFlow is not installed correctly. Face recognition is unavailable."
    )

        try:
            results = DeepFace.represent(
                img_path=temp_path,
                model_name="Facenet512",
                enforce_detection=True
            )
            
            if not results or len(results) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No face detected in the photo."
                )
            
            # Return the embedding corresponding to the first face found
            embedding = results[0]["embedding"]
            return embedding
            
        except ValueError as e:
            # DeepFace raises ValueError when it can't find a face
            if "Face could not be detected" in str(e) or "could not be detected" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No face detected in the photo."
                )
            raise e
            
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing face image: {str(e)}"
        )
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        # Reset cursor so it can be uploaded to Supabase right after
        upload_file.file.seek(0)

def extract_all_faces(upload_file: UploadFile) -> list[list[float]]:
    """
    Saves UploadFile to a temp file, runs DeepFace Facenet512,
    return all 512-dim embeddings for all detected faces.
    Raises HTTPException 400 if no faces detected.
    """
    try:
        from deepface import DeepFace
        DEEPFACE_AVAILABLE = True
    except ImportError:
        DEEPFACE_AVAILABLE = False

    _, ext = os.path.splitext(upload_file.filename or "")
    if not ext:
        ext = ".jpg"
        
    temp_filename = f"classroom_{uuid.uuid4()}{ext}"
    temp_path = os.path.join(tempfile.gettempdir(), temp_filename)
    
    try:
        compressed_buf = compress_upload_file(upload_file)
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(compressed_buf, buffer)
            
        if not DEEPFACE_AVAILABLE:
            # Fallback for systems where TensorFlow fails natively (simulate 3 faces for testing)
            raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="DeepFace/TensorFlow is not installed correctly. Face recognition is unavailable."
    )

        try:
            results = DeepFace.represent(
                img_path=temp_path,
                model_name="Facenet512",
                enforce_detection=True
            )
            
            if not results or len(results) == 0:
                raise HTTPException(status_code=400, detail="No faces detected in the photo.")
            
            return [result["embedding"] for result in results]
            
        except ValueError as e:
            if "Face could not be detected" in str(e) or "could not be detected" in str(e):
                raise HTTPException(status_code=400, detail="No faces detected in the photo.")
            raise e
            
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing class image: {str(e)}"
        )
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        upload_file.file.seek(0)

import math

def calculate_haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Returns distance in meters between two GPS points."""
    R = 6371000  # radius of Earth in meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def calculate_cosine_distance(vec1: list[float], vec2: list[float]) -> float:
    """Returns cosine distance. Lower means more similar. (0 to 2)"""
    if len(vec1) != len(vec2) or len(vec1) == 0:
        return 1.0 # Failed comparison
        
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    norm_a = math.sqrt(sum(a * a for a in vec1))
    norm_b = math.sqrt(sum(b * b for b in vec2))
    
    if norm_a == 0 or norm_b == 0:
        return 1.0
        
    similarity = dot_product / (norm_a * norm_b)
    # distance = 1 - similarity
    return 1 - similarity
