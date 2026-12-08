from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler
from contextlib import asynccontextmanager
import uvicorn

from database import engine, Base
from routers import facilities, medicines, invoices, alerts, patient, auth
from scheduler import run_daily_expiry_check

scheduler = BackgroundScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    scheduler.add_job(run_daily_expiry_check, "cron", hour=8, minute=0)
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(
    title="MedGuard API",
    description="Medicine Expiry & Waste Alert System",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://med-guard-platform.vercel.app",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Admin-Key"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(facilities.router, prefix="/api/facilities", tags=["Facilities"])
app.include_router(medicines.router, prefix="/api/medicines", tags=["Medicines"])
app.include_router(invoices.router, prefix="/api/invoices", tags=["Invoices"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts"])
app.include_router(patient.router, prefix="/api/patient", tags=["Patient"])

@app.get("/")
def root():
    return {"message": "MedGuard API is running", "version": "1.0.0"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
