from fastapi import APIRouter, Depends, Query, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from database import get_db, Medicine, Facility, PatientNotification, ExpiryStatus
from pydantic import BaseModel
import math
import json
import re

router = APIRouter()

GENERIC_MAP = {
    "crocin": "paracetamol", "dolo": "paracetamol", "calpol": "paracetamol",
    "augmentin": "amoxicillin clavulanate", "mox": "amoxicillin",
    "ciplox": "ciprofloxacin", "zithromax": "azithromycin",
    "taxim": "cefixime", "pan": "pantoprazole", "omez": "omeprazole",
    "metpure": "metoprolol", "telma": "telmisartan",
    "glycomet": "metformin", "januvia": "sitagliptin",
    "allegra": "fexofenadine", "cetiriz": "cetirizine",
    "combiflam": "ibuprofen paracetamol",
}

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = math.sin(d_lat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon/2)**2
    return R * 2 * math.asin(math.sqrt(a))

def stock_health_score(med: Medicine, distance_km: float) -> float:
    days = med.days_remaining or 0
    qty_score = min(med.quantity / 500, 1.0) * 30
    days_score = min(days / 365, 1.0) * 40
    distance_score = max(0, (20 - distance_km) / 20) * 30
    return qty_score + days_score + distance_score

@router.get("/facility/{facility_id}/medicines")
def get_public_facility_medicines(facility_id: int, db: Session = Depends(get_db)):
    """Expose only patient-facing stock fields, not internal batch or supplier records."""
    facility = db.query(Facility).filter(
        Facility.id == facility_id,
        Facility.verification_status == "verified"
    ).first()
    if not facility:
        return []

    medicines = db.query(Medicine).filter(
        Medicine.facility_id == facility_id,
        Medicine.is_active == True,
        Medicine.quantity > 0,
        Medicine.expiry_status != ExpiryStatus.expired
    ).order_by(Medicine.expiry_date.asc()).all()
    return [
        {
            "id": med.id,
            "name": med.name,
            "generic_name": med.generic_name,
            "quantity": med.quantity,
            "mrp": med.mrp,
            "expiry_date": str(med.expiry_date),
            "expiry_status": med.expiry_status,
        }
        for med in medicines
    ]

@router.get("/search")
def search_medicine(
    name: str = Query(..., min_length=2, max_length=100),
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(default=10, ge=1, le=50),
    govt_only: bool = Query(default=False),
    db: Session = Depends(get_db)
):
    generic_name = GENERIC_MAP.get(name.lower().split()[0], name.lower())
    facilities = db.query(Facility).all()
    results = []

    for facility in facilities:
        if facility.verification_status != "verified":
            continue
        if govt_only and facility.facility_type not in ["government_hospital", "phc"]:
            continue
        distance = haversine(lat, lng, facility.latitude, facility.longitude)
        if distance > radius_km:
            continue
        medicines = db.query(Medicine).filter(
            Medicine.facility_id == facility.id, Medicine.is_active == True, Medicine.quantity > 0,
            Medicine.expiry_status != ExpiryStatus.expired,
            or_(Medicine.name.ilike(f"%{name}%"), Medicine.generic_name.ilike(f"%{name}%"), Medicine.generic_name.ilike(f"%{generic_name}%"))
        ).order_by(Medicine.expiry_date.asc()).all()

        if medicines:
            best = medicines[0]
            score = stock_health_score(best, distance)
            results.append({
                "facility_id": facility.id, "facility_name": facility.name,
                "facility_type": facility.facility_type, "address": facility.address,
                "latitude": facility.latitude, "longitude": facility.longitude,
                "distance_km": round(distance, 2), "is_free": facility.is_free_medicines,
                "verification_status": facility.verification_status,
                "medicine_name": best.name, "generic_name": best.generic_name,
                "quantity": best.quantity, "mrp": best.mrp,
                "expiry_date": str(best.expiry_date), "days_remaining": best.days_remaining,
                "expiry_status": best.expiry_status, "stock_score": round(score, 1),
                "phone": facility.phone,
            })

    results.sort(key=lambda x: x["stock_score"], reverse=True)

    if not results:
        substitutes = get_substitutes(name, generic_name, lat, lng, radius_km, db)
        return {"found": False, "results": [], "substitutes": substitutes}

    return {"found": True, "results": results, "substitutes": []}

def get_substitutes(name, generic_name, lat, lng, radius_km, db):
    facilities = db.query(Facility).all()
    subs = []
    for facility in facilities:
        if facility.verification_status != "verified":
            continue
        distance = haversine(lat, lng, facility.latitude, facility.longitude)
        if distance > radius_km:
            continue
        meds = db.query(Medicine).filter(
            Medicine.facility_id == facility.id, Medicine.is_active == True, Medicine.quantity > 0,
            Medicine.expiry_status != ExpiryStatus.expired, Medicine.generic_name.ilike(f"%{generic_name}%")
        ).all()
        for m in meds:
            subs.append({"medicine_name": m.name, "generic_name": m.generic_name, "facility_name": facility.name, "distance_km": round(distance, 2), "quantity": m.quantity, "mrp": m.mrp, "is_free": facility.is_free_medicines})
    return subs[:5]

from fastapi import Form

@router.post("/prescription-scan")
async def scan_prescription(
    lat: float = Form(..., ge=-90, le=90),
    lng: float = Form(..., ge=-180, le=180),
    raw_text: str = Form(..., min_length=2, max_length=12000),
):
    """Accept medicine names extracted from the uploaded prescription by browser-side AI."""
    cleaned_text = raw_text.strip()
    try:
        parsed = json.loads(cleaned_text)
        if not isinstance(parsed, list):
            raise ValueError("Expected a JSON array")
        candidates = [
            item.get("name", "") if isinstance(item, dict) else item
            for item in parsed
        ]
    except (json.JSONDecodeError, ValueError):
        candidates = cleaned_text.splitlines()

    medicines_found = []
    seen = set()
    for candidate in candidates:
        if not isinstance(candidate, str):
            continue
        name = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", candidate).strip()
        name = re.sub(r"\s+", " ", name)
        if not name or len(name) > 100 or len(name) < 2:
            continue
        if name.lower() in {"medicine", "medicines", "medicine name", "prescription", "none", "n/a"}:
            continue
        key = name.casefold()
        if key not in seen:
            seen.add(key)
            medicines_found.append(name)

    return {
        "detected_medicines": medicines_found[:10],
        "search_lat": lat,
        "search_lng": lng,
    }

class NotificationRequest(BaseModel):
    medicine_name: str
    whatsapp_number: str

@router.post("/notify-me")
def register_notification(req: NotificationRequest, db: Session = Depends(get_db)):
    raise HTTPException(
        status_code=503,
        detail="Restock notifications are temporarily unavailable until phone-number ownership verification is implemented."
    )
