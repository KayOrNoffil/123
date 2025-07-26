from app import app, db, User
from werkzeug.security import generate_password_hash

def create_admin():
    """Create the admin account"""
    with app.app_context():
        # Check if admin already exists
        admin = User.query.filter_by(username='admin').first()
        if admin:
            print("Admin account already exists!")
            return
        
        # Create admin user
        admin = User(
            username='admin',
            email='admin@socialnet.com',
            password_hash=generate_password_hash('zxc666Cursed2'),
            is_admin=True,
            bio='System Administrator'
        )
        
        db.session.add(admin)
        db.session.commit()
        
        print("Admin account created successfully!")
        print("Username: admin")
        print("Password: zxc666Cursed2")

if __name__ == '__main__':
    create_admin()
