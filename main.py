from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

import models
from database import engine, get_db


# Create database tables
models.Base.metadata.create_all(bind=engine)

#FastAPI object creation
app = FastAPI(
    title="Multi-Vendor Payout & Settlement Engine"
)


# ==========================
# Request Models (pydentic)
# ==========================

class VendorCreate(BaseModel):
    name: str


class PayoutRequest(BaseModel):
    reference_id: str
    vendor_id: int
    amount: float


# ==========================
# API 1 : Create Vendor
# ==========================

@app.post("/vendors/", tags=["1. Vendors"])
def create_vendor(
    vendor: VendorCreate,
    db: Session = Depends(get_db)
):
    existing = (
        db.query(models.Vendor)
        .filter(models.Vendor.name == vendor.name)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Vendor already exists"
        )

    new_vendor = models.Vendor(name=vendor.name)

    db.add(new_vendor)
    db.commit()
    db.refresh(new_vendor)

    return {
        "id": new_vendor.id,
        "name": new_vendor.name,
        "total_paid": new_vendor.total_paid
    }


# ==========================
# API 2 : Process Payout
# ==========================

@app.post("/payouts/", tags=["2. Payouts"])
def process_payout(
    req: PayoutRequest,
    db: Session = Depends(get_db)
):

    # Check duplicate transaction
    existing_tx = (
        db.query(models.PayoutTransaction)
        .filter(
            models.PayoutTransaction.reference_id ==
            req.reference_id
        )
        .first()
    )

    if existing_tx:
        return {
            "message": "Duplicate request ignored (Already processed)",
            "reference_id": existing_tx.reference_id,
            "status": existing_tx.status
        }

    # Verify vendor exists (1st code create the vendor 2nd code uses vendor to pay)
    vendor = (
        db.query(models.Vendor)
        .filter(models.Vendor.id == req.vendor_id)
        .first()
    )


    if not vendor:
        raise HTTPException(
            status_code=404,
            detail="Vendor not found"
        )

    # Validate amount
    if req.amount <= 0:

        rejected_tx = models.PayoutTransaction(
            reference_id=req.reference_id,
            vendor_id=req.vendor_id,
            amount=req.amount,
            status="REJECTED",
            reason="Amount must be greater than zero"
        )

        db.add(rejected_tx)
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Invalid amount. Logged as REJECTED."
        )

    # Create payout transaction/atomic save
    new_tx = models.PayoutTransaction(
        reference_id=req.reference_id,
        vendor_id=req.vendor_id,
        amount=req.amount,
        status="SETTLED",
        reason="Processed successfully"
    )

    # Update vendor balance
    vendor.total_paid += req.amount

    db.add(new_tx)
    db.commit()
    db.refresh(new_tx)

    return {
        "message": "Payout Settled Successfully",
        "transaction_id": new_tx.id,
        "reference_id": new_tx.reference_id,
        "vendor_id": new_tx.vendor_id,
        "amount": new_tx.amount,
        "status": new_tx.status
    }


# ==========================
# API 3 : Settlement Report
# ==========================

@app.get("/reports/summary", tags=["3. Reports"])
def get_settlement_summary(
    db: Session = Depends(get_db)
):
    results = (
        db.query(
            models.Vendor.name,
            func.count(
                models.PayoutTransaction.id
            ).label("total_transactions"),
            func.sum(
                models.PayoutTransaction.amount
            ).label("total_settled_amount")
        )
        .join(models.PayoutTransaction)
        .filter(
            models.PayoutTransaction.status ==
            "SETTLED"
        )
        .group_by(models.Vendor.name)
        .all()
    )

    return [
        {
            "vendor": row.name,
            "total_transactions": row.total_transactions,
            "total_settled_amount":
                row.total_settled_amount or 0.0
        }
        for row in results
    ]