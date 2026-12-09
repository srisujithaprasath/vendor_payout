from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from database import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    total_paid = Column(Float, default=0.0)

    #vendor -> payout(one to many relationship)

    payouts = relationship(
        "PayoutTransaction",
        back_populates="vendor"
    )


class PayoutTransaction(Base):
    __tablename__ = "payout_transactions"

    id = Column(Integer, primary_key=True, index=True)

    reference_id = Column(
        String,
        unique=True,
        index=True,
        nullable=False
    )

    vendor_id = Column(
        Integer,
        ForeignKey("vendors.id"),
        nullable=False
    )

    amount = Column(Float, nullable=False)

    status = Column(String, default="SETTLED")

    reason = Column(String, nullable=True)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    vendor = relationship(
        "Vendor",
        back_populates="payouts"
    )