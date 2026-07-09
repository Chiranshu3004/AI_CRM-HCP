"""Seed the database with sample HCPs and a couple of interactions.

Run once after setting up the DB:

    python seed.py
"""
from __future__ import annotations

from datetime import date, timedelta

from app import models
from app.database import SessionLocal, init_db

SAMPLE_HCPS = [
    dict(
        name="Dr. Ananya Rao",
        specialty="Cardiology",
        institution="Apollo Hospitals",
        city="Bengaluru",
        email="ananya.rao@example.com",
        phone="+91-98860-11223",
        segment="A",
    ),
    dict(
        name="Dr. Vikram Mehta",
        specialty="Endocrinology",
        institution="Fortis Healthcare",
        city="Mumbai",
        email="vikram.mehta@example.com",
        phone="+91-99870-44556",
        segment="A",
    ),
    dict(
        name="Dr. Sneha Iyer",
        specialty="Oncology",
        institution="Tata Memorial Centre",
        city="Mumbai",
        email="sneha.iyer@example.com",
        phone="+91-98190-77889",
        segment="B",
    ),
    dict(
        name="Dr. Rahul Verma",
        specialty="General Medicine",
        institution="Max Super Speciality",
        city="Delhi",
        email="rahul.verma@example.com",
        phone="+91-98110-33445",
        segment="C",
    ),
]


def run() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(models.HCP).count() > 0:
            print("Database already seeded — skipping.")
            return

        hcps = [models.HCP(**h) for h in SAMPLE_HCPS]
        db.add_all(hcps)
        db.commit()
        for h in hcps:
            db.refresh(h)

        db.add_all(
            [
                models.Interaction(
                    hcp_id=hcps[0].id,
                    rep_name="Field Rep",
                    interaction_type="visit",
                    interaction_date=date.today() - timedelta(days=6),
                    channel="in-person",
                    notes="Discussed CardioGuard efficacy data; Dr. Rao was positive and "
                    "requested more dosing information. Left 3 sample packs.",
                    summary="Positive visit discussing CardioGuard efficacy; dosing info "
                    "requested; 3 samples left.",
                    sentiment="positive",
                    key_topics=["efficacy data", "dosing"],
                    products_discussed=["CardioGuard"],
                    samples_dropped=["CardioGuard 10mg"],
                    next_steps="Share detailed dosing guide and schedule a follow-up.",
                    status="logged",
                ),
                models.Interaction(
                    hcp_id=hcps[1].id,
                    rep_name="Field Rep",
                    interaction_type="call",
                    interaction_date=date.today() - timedelta(days=2),
                    channel="phone",
                    notes="Quick call with Dr. Mehta about GlucoBalance; neutral, wants to "
                    "see real-world evidence before prescribing.",
                    summary="Neutral call on GlucoBalance; awaiting real-world evidence.",
                    sentiment="neutral",
                    key_topics=["real-world evidence"],
                    products_discussed=["GlucoBalance"],
                    samples_dropped=[],
                    next_steps="Email RWE study links.",
                    status="logged",
                ),
            ]
        )
        db.commit()
        print(f"Seeded {len(hcps)} HCPs and 2 interactions.")
    finally:
        db.close()


if __name__ == "__main__":
    run()
