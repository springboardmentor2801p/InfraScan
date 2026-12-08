
from getpass import getpass
from app import app, db, User
from werkzeug.security import generate_password_hash

with app.app_context():
    print("Database:", db.engine.url.database)

    username = input("Enter the exact admin username: ").strip()
    user = User.query.filter_by(username=username).first()

    if user is None:
        print("User not found in this database.")
        print("Available usernames and roles:")
        for item in User.query.all():
            print(item.username, "-", item.role)
    else:
        password = getpass("Enter a new password (8+ characters): ")
        confirm = getpass("Confirm new password: ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")
        elif password != confirm:
            print("Passwords do not match.")
        else:
            user.password_hash = generate_password_hash(password)
            user.role = "admin"
            db.session.commit()
            print("Admin password reset successfully.")
            print("Username:", user.username)
            print("Role:", user.role)
