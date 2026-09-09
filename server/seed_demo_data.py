import os
from datetime import date, datetime
from dotenv import load_dotenv
from sqlalchemy import select
from sqlalchemy.orm import Session

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from database import engine
from models import (
    User,
    DonorProfile,
    DonorAvailability,
    DonorLocation,
    RecipientProfile,
    Hospital,
)
from auth.security import hash_password

ENABLE_DEMO_SEED = os.getenv("ENABLE_DEMO_SEED", "true").lower() in ("true", "1", "yes")

# Configurable demo credentials
DEMO_RECIPIENT_EMAIL = os.getenv("DEMO_RECIPIENT_EMAIL", "demo.recipient@hemogo.com")
DEMO_RECIPIENT_PASSWORD = os.getenv("DEMO_RECIPIENT_PASSWORD", "HemoGO_Recipient_2026!")

DEMO_DONOR_EMAIL = os.getenv("DEMO_DONOR_EMAIL", "demo.donor@hemogo.com")
DEMO_DONOR_PASSWORD = os.getenv("DEMO_DONOR_PASSWORD", "HemoGO_Donor_2026!")

DEMO_ADMIN_EMAIL = os.getenv("DEMO_ADMIN_EMAIL", "demo.admin@hemogo.com")
DEMO_ADMIN_PASSWORD = os.getenv("DEMO_ADMIN_PASSWORD", "HemoGO_Admin_2026!")


def seed_hospitals(db: Session):
    hospitals_data = [
        {
            "name": "Apollo Hospital Jubilee Hills",
            "reg": "REG-HYD-APOLLO-01",
            "phone": "04023607777",
            "email": "emergency@apollo-hyderabad.com",
            "address": "Road No 72, Jubilee Hills",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500033",
            "latitude": 17.4156000,
            "longitude": 78.4124000,
        },
        {
            "name": "Care Hospital Banjara Hills",
            "reg": "REG-HYD-CARE-02",
            "phone": "04061656565",
            "email": "emergency@carehospitals.com",
            "address": "Road No 1, Banjara Hills",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500034",
            "latitude": 17.4184000,
            "longitude": 78.4485000,
        },
        {
            "name": "HemoGO Demo Hospital",
            "reg": "REG-HYD-DEMO-03",
            "phone": "04012345678",
            "email": "hospital@hemogo.org",
            "address": "Abids Health Square",
            "city": "Hyderabad",
            "state": "Telangana",
            "postal_code": "500001",
            "latitude": 17.3850440,
            "longitude": 78.4866710,
        },
    ]

    for h in hospitals_data:
        existing = db.scalar(select(Hospital).where(Hospital.registration_number == h["reg"]))
        if not existing:
            # Also check by name
            existing = db.scalar(select(Hospital).where(Hospital.name == h["name"]))
        
        if existing:
            existing.name = h["name"]
            existing.phone = h["phone"]
            existing.email = h["email"]
            existing.address_line = h["address"]
            existing.city = h["city"]
            existing.state = h["state"]
            existing.postal_code = h["postal_code"]
            existing.latitude = h["latitude"]
            existing.longitude = h["longitude"]
            existing.is_active = True
            existing.is_verified = True
        else:
            hospital = Hospital(
                name=h["name"],
                registration_number=h["reg"],
                phone=h["phone"],
                email=h["email"],
                address_line=h["address"],
                city=h["city"],
                state=h["state"],
                postal_code=h["postal_code"],
                latitude=h["latitude"],
                longitude=h["longitude"],
                is_active=True,
                is_verified=True,
            )
            db.add(hospital)
    db.commit()


def seed_demo_users(db: Session):
    # 1. Admin User
    admin = db.scalar(select(User).where(User.email == DEMO_ADMIN_EMAIL))
    if not admin:
        admin = User(
            full_name="HemoGO System Admin",
            email=DEMO_ADMIN_EMAIL,
            phone="9000000000",
            password_hash=hash_password(DEMO_ADMIN_PASSWORD),
            role="ADMIN",
            is_active=True,
            is_verified=True,
        )
        db.add(admin)
    else:
        admin.password_hash = hash_password(DEMO_ADMIN_PASSWORD)
        admin.is_active = True
        admin.is_verified = True
    db.flush()

    # 2. Recipient User
    recipient = db.scalar(select(User).where(User.email == DEMO_RECIPIENT_EMAIL))
    if not recipient:
        recipient = User(
            full_name="Demo Recipient",
            email=DEMO_RECIPIENT_EMAIL,
            phone="9000000002",
            password_hash=hash_password(DEMO_RECIPIENT_PASSWORD),
            role="RECIPIENT",
            is_active=True,
            is_verified=True,
        )
        db.add(recipient)
        db.flush()
    else:
        recipient.password_hash = hash_password(DEMO_RECIPIENT_PASSWORD)
        recipient.is_active = True
        recipient.is_verified = True

    rec_profile = db.scalar(select(RecipientProfile).where(RecipientProfile.user_id == recipient.id))
    if not rec_profile:
        rec_profile = RecipientProfile(
            user_id=recipient.id,
            blood_group="O_POSITIVE",
            date_of_birth=date(1998, 6, 10),
            gender="FEMALE",
            emergency_contact_name="Emergency Response Contact",
            emergency_contact_phone="9000000099",
        )
        db.add(rec_profile)

    # 3. Main Demo Donor
    donor = db.scalar(select(User).where(User.email == DEMO_DONOR_EMAIL))
    if not donor:
        donor = User(
            full_name="Demo Donor",
            email=DEMO_DONOR_EMAIL,
            phone="9000000001",
            password_hash=hash_password(DEMO_DONOR_PASSWORD),
            role="DONOR",
            is_active=True,
            is_verified=True,
        )
        db.add(donor)
        db.flush()
    else:
        donor.password_hash = hash_password(DEMO_DONOR_PASSWORD)
        donor.is_active = True
        donor.is_verified = True

    donor_profile = db.scalar(select(DonorProfile).where(DonorProfile.user_id == donor.id))
    if not donor_profile:
        donor_profile = DonorProfile(
            user_id=donor.id,
            blood_group="O_POSITIVE",
            date_of_birth=date(2000, 1, 15),
            gender="MALE",
            preliminary_eligible=True,
            medically_verified=True,
            donor_status="ACTIVE",
            dnd_enabled=False,
            successful_donations=3,
            total_accepted_requests=4,
            total_completed_requests=3,
        )
        db.add(donor_profile)
        db.flush()
    else:
        donor_profile.preliminary_eligible = True
        donor_profile.medically_verified = True
        donor_profile.donor_status = "ACTIVE"
        donor_profile.dnd_enabled = False

    donor_avail = db.scalar(select(DonorAvailability).where(DonorAvailability.donor_id == donor_profile.id))
    if not donor_avail:
        donor_avail = DonorAvailability(
            donor_id=donor_profile.id,
            is_available=True,
            dnd_enabled=False,
        )
        db.add(donor_avail)
    else:
        donor_avail.is_available = True
        donor_avail.dnd_enabled = False

    # Location in Hyderabad near Jubilee Hills
    donor_loc = db.scalar(select(DonorLocation).where(DonorLocation.donor_id == donor_profile.id, DonorLocation.is_current == True))
    if not donor_loc:
        donor_loc = DonorLocation(
            donor_id=donor_profile.id,
            latitude=17.4200000,
            longitude=78.4150000,
            accuracy_meters=15.0,
            is_current=True,
        )
        db.add(donor_loc)

    # 4. Additional donors matching the existing UI cards (Rahul, Arjun, Priya)
    extra_donors = [
        {
            "name": "Rahul Kumar",
            "email": "rahul.kumar@hemogo.org",
            "phone": "9876543210",
            "blood_group": "O_POSITIVE",
            "lat": 17.4250000,
            "lng": 78.4200000,
            "donations": 5,
        },
        {
            "name": "Arjun Reddy",
            "email": "arjun.reddy@hemogo.org",
            "phone": "9876543211",
            "blood_group": "O_POSITIVE",
            "lat": 17.4350000,
            "lng": 78.4350000,
            "donations": 4,
        },
        {
            "name": "Priya Sharma",
            "email": "priya.sharma@hemogo.org",
            "phone": "9876543212",
            "blood_group": "O_POSITIVE",
            "lat": 17.4450000,
            "lng": 78.4450000,
            "donations": 6,
        },
    ]

    for d in extra_donors:
        user = db.scalar(select(User).where(User.email == d["email"]))
        if not user:
            user = User(
                full_name=d["name"],
                email=d["email"],
                phone=d["phone"],
                password_hash=hash_password(DEMO_DONOR_PASSWORD),
                role="DONOR",
                is_active=True,
                is_verified=True,
            )
            db.add(user)
            db.flush()
        
        dp = db.scalar(select(DonorProfile).where(DonorProfile.user_id == user.id))
        if not dp:
            dp = DonorProfile(
                user_id=user.id,
                blood_group=d["blood_group"],
                date_of_birth=date(1996, 5, 20),
                gender="OTHER",
                preliminary_eligible=True,
                medically_verified=True,
                donor_status="ACTIVE",
                dnd_enabled=False,
                successful_donations=d["donations"],
                total_accepted_requests=d["donations"],
                total_completed_requests=d["donations"],
            )
            db.add(dp)
            db.flush()
        else:
            dp.preliminary_eligible = True
            dp.medically_verified = True
            dp.donor_status = "ACTIVE"
            dp.dnd_enabled = False

        da = db.scalar(select(DonorAvailability).where(DonorAvailability.donor_id == dp.id))
        if not da:
            da = DonorAvailability(donor_id=dp.id, is_available=True, dnd_enabled=False)
            db.add(da)
        else:
            da.is_available = True
            da.dnd_enabled = False

        dl = db.scalar(select(DonorLocation).where(DonorLocation.donor_id == dp.id, DonorLocation.is_current == True))
        if not dl:
            dl = DonorLocation(
                donor_id=dp.id,
                latitude=d["lat"],
                longitude=d["lng"],
                accuracy_meters=20.0,
                is_current=True,
            )
            db.add(dl)

    db.commit()


def run_seeder():
    if not ENABLE_DEMO_SEED:
        print("Demo data seeding is disabled via ENABLE_DEMO_SEED=false.")
        return

    with Session(engine) as db:
        seed_hospitals(db)
        seed_demo_users(db)
        print("Demo data successfully seeded for local testing/prototype environment.")


if __name__ == "__main__":
    run_seeder()
