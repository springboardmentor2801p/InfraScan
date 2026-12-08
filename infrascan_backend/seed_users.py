from database import SessionLocal
import models
from auth_utils import hash_password

db = SessionLocal()

# Standard test password
DEFAULT_PASSWORD = "Password@123"
hashed_pwd = hash_password(DEFAULT_PASSWORD)

SEED_USERS = [
    {
        "email": "admin@infrascan.com",
        "full_name": "System Administrator",
        "role": "Administrator",
        "department": "Platform Operations"
    },
    {
        "email": "manager@infrascan.com",
        "full_name": "Sarah Jenkins",
        "role": "Infrastructure_Manager",
        "department": "Department of Transportation"
    },
    {
        "email": "civil@infrascan.com",
        "full_name": "Dr. Aris Thorne",
        "role": "Civil_Engineer",
        "department": "Structural Safety Division"
    },
    {
        "email": "inspector@infrascan.com",
        "full_name": "John Doe",
        "role": "Infrastructure_Inspector",
        "department": "Field Inspection Services"
    },
    {
        "email": "maintenance@infrascan.com",
        "full_name": "Marcus Vance",
        "role": "Maintenance_Engineer",
        "department": "Roadway Maintenance Crew"
    }
]

print("Seeding genuine bcrypt password hashes...")
for user_data in SEED_USERS:
    user = db.query(models.User).filter(models.User.email == user_data["email"]).first()
    if user:
        user.password_hash = hashed_pwd
        user.role = user_data["role"]
        user.full_name = user_data["full_name"]
        user.department = user_data["department"]
        user.is_active = True
        user.is_approved = True
        print(f"  [OK] Updated & Approved: {user_data['email']}")
    else:
        new_user = models.User(
            email=user_data["email"],
            password_hash=hashed_pwd,
            full_name=user_data["full_name"],
            role=user_data["role"],
            department=user_data["department"],
            is_active=True,
            is_approved=True
        )
        db.add(new_user)
        print(f"  [OK] Created & Approved: {user_data['email']}")

db.commit()
db.close()
print("All 5 seed accounts are now ready with password: Password@123")