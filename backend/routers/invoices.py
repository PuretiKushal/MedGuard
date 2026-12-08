from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from database import get_db, Invoice, Medicine
from scheduler import calculate_expiry_status
from ai_services import normalize_medicine_name
import re
from datetime import datetime, date
from typing import List
from routers.auth import get_current_user, ensure_facility_access


router = APIRouter()

GENERIC_MAP = {
    "crocin": "paracetamol", "dolo": "paracetamol", "calpol": "paracetamol",
    "augmentin": "amoxicillin clavulanate", "mox": "amoxicillin",
    "ciplox": "ciprofloxacin", "zithromax": "azithromycin",
    "taxim": "cefixime", "pan": "pantoprazole", "omez": "omeprazole",
}

def parse_date(date_str: str) -> date | None:
    date_str = date_str.strip()
    formats = ["%d/%m/%Y", "%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%m-%Y", "%b-%Y", "%B-%Y"]
    for fmt in formats:
        try:
            parsed = datetime.strptime(date_str, fmt)
            if fmt in ["%m/%Y", "%m-%Y", "%b-%Y", "%B-%Y"]:
                import calendar
                last_day = calendar.monthrange(parsed.year, parsed.month)[1]
                return date(parsed.year, parsed.month, last_day)
            return parsed.date()
        except:
            continue
    return None



def parse_invoice_text(text: str) -> List[dict]:
    medicines = []
    lines = text.strip().split("\n")
    date_pattern = re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{4}|\d{2}[/-]\d{4}|\d{4}-\d{2}-\d{2})\b")
    qty_pattern = re.compile(r"\b(\d{1,5})\s*(tabs?|caps?|ml|mg|tablets?|capsules?|units?)?\b", re.IGNORECASE)

    for line in lines:
        line = line.strip()
        if len(line) < 5:
            continue
        dates = date_pattern.findall(line)
        if len(dates) >= 1:
            parts = line.split()
            name_parts = []
            for p in parts:
                if re.match(r"^\d", p):
                    break
                name_parts.append(p)
            raw_name = " ".join(name_parts).strip()
            if len(raw_name) < 3:
                continue
            qty_match = qty_pattern.search(line)
            quantity = int(qty_match.group(1)) if qty_match else 100
            expiry_date = parse_date(dates[-1]) if dates else None
            mfg_date = parse_date(dates[0]) if len(dates) >= 2 else None
            if expiry_date:
                # AI-assisted name cleanup — defensive, falls back to raw name if it fails
                normalized = normalize_medicine_name(raw_name, GENERIC_MAP)
                medicines.append({
                    "name": normalized["cleaned_name"],
                    "raw_ocr_name": raw_name,
                    "ai_suggested_generic": normalized["suggested_generic"],
                    "quantity": quantity,
                    "expiry_date": str(expiry_date),
                    "manufacturing_date": str(mfg_date) if mfg_date else None,
                    "batch_number": "",
                    "supplier": "",
                })
    return medicines

@router.post("/upload")
async def upload_invoice(
    facility_id: int = Form(...), invoice_type: str = Form("incoming"),
    supplier_name: str = Form(""), structured_medicines: str = Form(...),
    db: Session = Depends(get_db), current_user = Depends(get_current_user)
):
    ensure_facility_access(current_user, facility_id)
    import json
    try:
        extracted = json.loads(structured_medicines)
        if not isinstance(extracted, list):
            extracted = []
    except Exception:
        extracted = []
    return {
        "extracted_medicines": extracted,
        "facility_id": facility_id, "invoice_type": invoice_type,
        "supplier": supplier_name, "count": len(extracted)
    }

from pydantic import BaseModel

class ConfirmInvoiceRequest(BaseModel):
    facility_id: int
    invoice_type: str
    supplier_name: str
    medicines_data: List[dict]

@router.post("/confirm")
def confirm_invoice(req: ConfirmInvoiceRequest, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    ensure_facility_access(current_user, req.facility_id)
    if req.invoice_type not in {"incoming", "outgoing"}:
        raise HTTPException(status_code=400, detail="Invoice type must be incoming or outgoing")
    if not req.medicines_data or len(req.medicines_data) > 200:
        raise HTTPException(status_code=400, detail="Invoice must contain between 1 and 200 medicine items")

    # Validate every line before changing inventory.
    normalized = []
    for med in req.medicines_data:
        if not isinstance(med, dict):
            raise HTTPException(status_code=400, detail="Invalid medicine line item")
        name = med.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 200:
            raise HTTPException(status_code=400, detail="Each medicine requires a valid name")
        try:
            raw_quantity = med.get("quantity", 0)
            if isinstance(raw_quantity, bool) or not isinstance(raw_quantity, int):
                raise ValueError()
            quantity = raw_quantity
            expiry_date = date.fromisoformat(med["expiry_date"])
            manufacturing_date = date.fromisoformat(med["manufacturing_date"]) if med.get("manufacturing_date") else None
            if quantity <= 0 or quantity > 10000000:
                raise ValueError()
            if manufacturing_date and (manufacturing_date > expiry_date or manufacturing_date > date.today()):
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Medicine quantity and dates are invalid")

        normalized.append({
            **med,
            "name": name.strip(),
            "quantity": quantity,
            "expiry_date": expiry_date,
            "manufacturing_date": manufacturing_date,
        })

    # For outgoing invoices, ensure the facility has enough stock before any deduction.
    if req.invoice_type == "outgoing":
        requested = {}
        for med in normalized:
            requested[med["name"]] = requested.get(med["name"], 0) + med["quantity"]
        for name, quantity in requested.items():
            batches = db.query(Medicine).filter(
                Medicine.facility_id == req.facility_id,
                Medicine.name == name,
                Medicine.is_active == True,
                Medicine.quantity > 0,
                Medicine.expiry_date >= date.today(),
            ).order_by(Medicine.expiry_date.asc(), Medicine.id.asc()).with_for_update().all()
            if sum(batch.quantity for batch in batches) < quantity:
                raise HTTPException(status_code=409, detail=f"Insufficient non-expired stock for {name}")

    invoice = Invoice(
        facility_id=req.facility_id,
        invoice_type=req.invoice_type,
        supplier_name=req.supplier_name,
        invoice_date=date.today(),
        processed=True,
    )
    db.add(invoice)

    saved = []
    try:
        for med in normalized:
            if req.invoice_type == "incoming":
                status, days = calculate_expiry_status(med["expiry_date"])
                batch_number = med.get("batch_number") or ""
                existing = None
                if batch_number:
                    existing = db.query(Medicine).filter(
                        Medicine.facility_id == req.facility_id,
                        Medicine.name == med["name"],
                        Medicine.batch_number == batch_number,
                        Medicine.is_active == True,
                    ).with_for_update().first()
                    if existing and (
                        existing.expiry_date != med["expiry_date"] or
                        existing.manufacturing_date != med["manufacturing_date"]
                    ):
                        raise HTTPException(status_code=409, detail=f"Batch details conflict for {med['name']}.")
                if existing:
                    existing.quantity += med["quantity"]
                else:
                    db.add(Medicine(
                        facility_id=req.facility_id,
                        name=med["name"],
                        generic_name=med.get("ai_suggested_generic") or med.get("generic_name"),
                        batch_number=batch_number,
                        supplier=req.supplier_name or med.get("supplier", ""),
                        quantity=med["quantity"],
                        expiry_date=med["expiry_date"],
                        manufacturing_date=med["manufacturing_date"],
                        expiry_status=status,
                        days_remaining=days,
                        disposal_status="pending_disposal" if status == "expired" else "active",
                    ))
            else:
                remaining = med["quantity"]
                batches = db.query(Medicine).filter(
                    Medicine.facility_id == req.facility_id,
                    Medicine.name == med["name"],
                    Medicine.is_active == True,
                    Medicine.quantity > 0,
                    Medicine.expiry_date >= date.today(),
                ).order_by(Medicine.expiry_date.asc(), Medicine.id.asc()).with_for_update().all()
                for batch in batches:
                    deduction = min(batch.quantity, remaining)
                    batch.quantity -= deduction
                    remaining -= deduction
                    if remaining == 0:
                        break
            saved.append(med["name"])

        db.commit()
    except Exception:
        db.rollback()
        raise

    return {"message": f"{len(saved)} medicines processed", "medicines": saved}
