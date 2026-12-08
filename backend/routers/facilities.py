from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Header, Request
from fastapi.responses import FileResponse
import mimetypes
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel, Field
from database import get_db, Facility, User, FacilityType, RegistrationAttempt
from ai_services import screen_facility_registration
from security import hash_password
from routers.auth import get_current_user, ensure_facility_access, get_secret_key
from datetime import datetime, timedelta
import hashlib
import hmac
import os
import uuid

router = APIRouter()

@router.get("/")
def get_all_facilities(db: Session = Depends(get_db)):
    facilities = db.query(Facility).filter(Facility.verification_status == "verified").all()
    return [
        {
            "id": f.id, "name": f.name, "facility_type": f.facility_type,
            "address": f.address, "area": f.area, "city": f.city,
            "latitude": f.latitude, "longitude": f.longitude, "phone": f.phone,
            "is_free_medicines": f.is_free_medicines,
            "verification_status": f.verification_status,
        }
        for f in facilities
    ]

@router.get("/{facility_id:int}")
def get_facility(facility_id: int, db: Session = Depends(get_db)):
    # Public facility details are available only after verification.
    f = db.query(Facility).filter(
        Facility.id == facility_id,
        Facility.verification_status == "verified"
    ).first()
    if not f:
        raise HTTPException(status_code=404, detail="Facility not found")
    return {
        "id": f.id, "name": f.name, "facility_type": f.facility_type,
        "address": f.address, "area": f.area, "latitude": f.latitude,
        "longitude": f.longitude, "phone": f.phone,
        "is_free_medicines": f.is_free_medicines,
        "verification_status": f.verification_status,
    }

@router.get("/{facility_id}/stats")
def get_facility_stats(facility_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    ensure_facility_access(current_user, facility_id)
    from database import Medicine, ExpiryStatus
    meds = db.query(Medicine).filter(
        Medicine.facility_id == facility_id, Medicine.is_active == True
    ).all()
    expired_meds = [m for m in meds if m.expiry_status == ExpiryStatus.expired]
    return {
        "total": len(meds),
        "safe": sum(1 for m in meds if m.expiry_status == ExpiryStatus.safe),
        "warning": sum(1 for m in meds if m.expiry_status == ExpiryStatus.warning),
        "critical": sum(1 for m in meds if m.expiry_status == ExpiryStatus.critical),
        "expired": len(expired_meds),
        "pending_disposal": sum(1 for m in expired_meds if m.disposal_status == "pending_disposal"),
        "disposed": sum(1 for m in expired_meds if m.disposal_status == "disposed"),
    }

class RegisterFacilityRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    facility_type: FacilityType
    address: str = Field(min_length=5, max_length=500)
    area: str = Field(min_length=2, max_length=100)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    phone: str = Field(min_length=7, max_length=20)
    email: str = Field(min_length=5, max_length=100)
    admin_whatsapp: str = Field(min_length=7, max_length=20)
    is_free_medicines: bool = False
    admin_name: str = Field(min_length=2, max_length=100)
    admin_email: str = Field(min_length=5, max_length=100)
    admin_password: str = Field(min_length=12, max_length=128)


def enforce_registration_rate_limit(db: Session, client_ip: str) -> None:
    # Store a keyed hash rather than a raw IP address.
    secret = get_secret_key().encode()
    ip_hash = hmac.new(secret, client_ip.encode(), hashlib.sha256).hexdigest()

    # Serialize requests from the same IP so simultaneous requests cannot bypass the limit.
    lock_id = int(ip_hash[:15], 16)
    db.execute(text("SELECT pg_advisory_xact_lock(:lock_id)"), {"lock_id": lock_id})

    now = datetime.utcnow()
    day_ago = now - timedelta(hours=24)
    db.query(RegistrationAttempt).filter(
        RegistrationAttempt.attempted_at < day_ago
    ).delete(synchronize_session=False)

    recent_hour = db.query(RegistrationAttempt).filter(
        RegistrationAttempt.ip_hash == ip_hash,
        RegistrationAttempt.attempted_at >= now - timedelta(hours=1)
    ).count()
    recent_day = db.query(RegistrationAttempt).filter(
        RegistrationAttempt.ip_hash == ip_hash,
        RegistrationAttempt.attempted_at >= day_ago
    ).count()

    if recent_hour >= 3 or recent_day >= 10:
        db.rollback()
        raise HTTPException(
            status_code=429,
            detail="Too many registration attempts. Please try again later."
        )

    db.add(RegistrationAttempt(ip_hash=ip_hash))
    # Persist the attempt before the external AI call, including failed screening attempts.
    db.commit()


@router.post("/register")
def register_facility(req: RegisterFacilityRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else None
    if not client_ip:
        raise HTTPException(status_code=503, detail="Registration is temporarily unavailable.")

    enforce_registration_rate_limit(db, client_ip)

    existing_user = db.query(User).filter(User.email == req.admin_email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="This admin email is already registered.")

    existing_names = [f.name for f in db.query(Facility.name).all()]

    screening = screen_facility_registration(
        name=req.name, address=req.address, area=req.area,
        phone=req.phone, email=req.email,
        latitude=req.latitude, longitude=req.longitude,
        existing_facility_names=existing_names
    )

    facility = Facility(
        name=req.name, facility_type=req.facility_type, address=req.address,
        area=req.area, latitude=req.latitude, longitude=req.longitude,
        phone=req.phone, email=req.email, admin_whatsapp=req.admin_whatsapp,
        is_free_medicines=req.is_free_medicines,
        verification_status=screening["status"],
        verification_reason=screening["reason"],
    )
    db.add(facility)
    db.flush()

    user = User(
        facility_id=facility.id, name=req.admin_name,
        email=req.admin_email, hashed_password=hash_password(req.admin_password)
    )
    db.add(user)
    db.commit()

    return {
        "message": "Facility registered successfully",
        "facility_id": facility.id,
        "verification_status": facility.verification_status,
        "verification_reason": facility.verification_reason,
    }

@router.post("/{facility_id}/upload-proof")
async def upload_proof_document(facility_id: int, file: UploadFile = File(...), db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    ensure_facility_access(current_user, facility_id)
    facility = db.query(Facility).filter(Facility.id == facility_id).first()
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")

    allowed_types = {
        "application/pdf": ".pdf",
        "image/jpeg": ".jpg",
        "image/png": ".png",
    }
    extension = allowed_types.get(file.content_type)
    if not extension:
        raise HTTPException(status_code=400, detail="Only PDF, JPEG, and PNG documents are allowed.")

    content = await file.read(5 * 1024 * 1024 + 1)
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File must be 5 MB or smaller.")

    # Verify file signatures; the multipart Content-Type alone is client-controlled.
    valid_signature = (
        (file.content_type == "application/pdf" and content.startswith(b"%PDF-")) or
        (file.content_type == "image/jpeg" and content.startswith(b"\xff\xd8\xff")) or
        (file.content_type == "image/png" and content.startswith(b"\x89PNG\r\n\x1a\n"))
    )
    if not valid_signature:
        raise HTTPException(status_code=400, detail="File content does not match its declared type.")

    # Use a generated name; never trust the client-supplied filename for a filesystem path.
    os.makedirs("uploads/proofs", exist_ok=True)
    file_path = f"uploads/proofs/facility_{facility_id}_{uuid.uuid4().hex}{extension}"
    with open(file_path, "wb") as output:
        output.write(content)

    facility.proof_document_path = file_path
    db.commit()
    return {"message": "Proof document uploaded. Awaiting manual review."}

# ===== Admin-only endpoints =====
ADMIN_KEY = os.getenv("ADMIN_SECRET_KEY")

def check_admin_key(admin_key: str):
    if not ADMIN_KEY or len(ADMIN_KEY) < 32:
        raise HTTPException(status_code=503, detail="Admin verification is not configured with a sufficiently strong key.")
    if not hmac.compare_digest(admin_key, ADMIN_KEY):
        raise HTTPException(status_code=403, detail="Invalid admin key")

@router.get("/admin/pending-review")
def get_pending_facilities(
    admin_key: str = Header(..., alias="X-Admin-Key"),
    db: Session = Depends(get_db)
):
    check_admin_key(admin_key)
    facilities = db.query(Facility).filter(Facility.verification_status == "pending_review").all()
    return [
        {
            "id": f.id, "name": f.name, "address": f.address,
            "verification_reason": f.verification_reason,
            "proof_document_path": f.proof_document_path,
            "created_at": str(f.created_at),
        }
        for f in facilities
    ]

@router.get("/admin/{facility_id}/proof")
def download_facility_proof(
    facility_id: int,
    admin_key: str = Header(..., alias="X-Admin-Key"),
    db: Session = Depends(get_db)
):
    check_admin_key(admin_key)
    facility = db.query(Facility).filter(Facility.id == facility_id).first()
    if not facility or not facility.proof_document_path:
        raise HTTPException(status_code=404, detail="Proof document not found")

    proof_dir = os.path.realpath(os.path.join("uploads", "proofs"))
    file_path = os.path.realpath(facility.proof_document_path)
    if os.path.commonpath([proof_dir, file_path]) != proof_dir or not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="Proof document is unavailable")

    media_type = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
    return FileResponse(file_path, media_type=media_type, filename=os.path.basename(file_path))


@router.post("/admin/{facility_id}/verify")
def verify_facility(
    facility_id: int,
    admin_key: str = Header(..., alias="X-Admin-Key"),
    db: Session = Depends(get_db)
):
    check_admin_key(admin_key)
    facility = db.query(Facility).filter(Facility.id == facility_id).first()
    if not facility:
        raise HTTPException(status_code=404, detail="Facility not found")
    if not facility.proof_document_path:
        raise HTTPException(status_code=409, detail="A proof document must be uploaded before verification.")
    proof_dir = os.path.realpath(os.path.join("uploads", "proofs"))
    proof_path = os.path.realpath(facility.proof_document_path)
    if os.path.commonpath([proof_dir, proof_path]) != proof_dir or not os.path.isfile(proof_path):
        raise HTTPException(status_code=409, detail="The uploaded proof document is unavailable; upload it again before verification.")
    facility.verification_status = "verified"
    facility.verification_reason = None
    db.commit()
    return {"message": f"{facility.name} is now verified"}
