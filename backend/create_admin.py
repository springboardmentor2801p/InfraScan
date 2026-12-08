
from getpass import getpass
from app import app, db, User
from werkzeug.security import generate_password_hash

with app.app_context():
    username = input("Enter admin username: ").strip()

    if len(username) < 3:
        print("Username must contain at least 3 characters.")
    else:
        password = getpass("Enter admin password (minimum 8 characters): ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
        else:
            confirm = getpass("Confirm admin password: ")

            if password != confirm:
                print("Passwords do not match.")
            else:
                admin_user = User.query.filter_by(
                    username=username
                ).first()

                if admin_user:
                    admin_user.password_hash = generate_password_hash(password)
                    admin_user.role = "admin"
                    print("Existing account promoted to admin.")
                else:
                    admin_user = User(
                        username=username,
                        password_hash=generate_password_hash(password),
                        role="admin"
                    )
                    db.session.add(admin_user)
                    print("Admin account created.")

                db.session.commit()
                print("Admin setup successful.")
