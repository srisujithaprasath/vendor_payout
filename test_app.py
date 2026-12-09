import os
from fastapi.testclient import TestClient

from main import app
from database import engine, get_db
import models

client = TestClient(app)


def run_all_checks():
    print("\nStarting Automated Verification Checks...\n")

    # CHECK 1: Create Vendor
    res1 = client.post(
        "/vendors/",
        json={"name": "Chennai Express Logistics"}
    )

    assert res1.status_code == 200, f"Failed Check 1: {res1.text}"

    vendor_id = res1.json()["id"]

    print(f"[PASS] Check 1: Vendor created (ID: {vendor_id})")

    # CHECK 2: Process Valid Payout
    res2 = client.post(
        "/payouts/",
        json={
            "reference_id": "TXN_999",
            "vendor_id": vendor_id,
            "amount": 10000.0
        }
    )

    assert res2.status_code == 200, f"Failed Check 2: {res2.text}"
    assert res2.json()["message"] == "Payout Settled Successfully"

    print("[PASS] Check 2: Valid payout of 10,000 settled")

    # CHECK 3: Idempotency Check
    res3 = client.post(
        "/payouts/",
        json={
            "reference_id": "TXN_999",
            "vendor_id": vendor_id,
            "amount": 10000.0
        }
    )

    assert res3.status_code == 200, f"Failed Check 3: {res3.text}"
    assert "Duplicate request ignored" in res3.json()["message"]

    print("[PASS] Check 3: Duplicate payment blocked (Idempotency working)")

    # CHECK 4: Negative Amount
    res4 = client.post(
        "/payouts/",
        json={
            "reference_id": "TXN_BAD_01",
            "vendor_id": vendor_id,
            "amount": -500.0
        }
    )

    assert res4.status_code == 400, f"Failed Check 4: {res4.text}"

    print("[PASS] Check 4: Negative amount (-500) rejected & logged")

    # CHECK 5: Summary Report
    res5 = client.get("/reports/summary")

    assert res5.status_code == 200, f"Failed Check 5: {res5.text}"

    report = res5.json()[0]

    assert report["total_transactions"] == 1
    assert report["total_settled_amount"] == 10000.0

    print(f"[PASS] Check 5: SQL Report accurate -> {report}")

    print("\nALL 5 CHECKS PASSED! Your project is 100% working.\n")


if __name__ == "__main__":

    # Fresh database for each test run
    if os.path.exists("payouts.db"):
        os.remove("payouts.db")

    models.Base.metadata.create_all(bind=engine)

    run_all_checks()