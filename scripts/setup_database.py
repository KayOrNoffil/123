from app import app, db, User, Post, Like
from werkzeug.security import generate_password_hash

def setup_database():
    """Initialize the database with sample data"""
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Check if we already have users
        if User.query.first():
            print("Database already has data. Skipping setup.")
            return
        
        # Create sample users
        users = [
            User(
                username='john_doe',
                email='john@example.com',
                password_hash=generate_password_hash('password123')
            ),
            User(
                username='jane_smith',
                email='jane@example.com',
                password_hash=generate_password_hash('password123')
            ),
            User(
                username='bob_wilson',
                email='bob@example.com',
                password_hash=generate_password_hash('password123')
            )
        ]
        
        for user in users:
            db.session.add(user)
        
        db.session.commit()
        
        # Create sample posts
        posts = [
            Post(content="Welcome to our social network! 🎉", user_id=1),
            Post(content="Just had an amazing coffee this morning ☕", user_id=2),
            Post(content="Working on some exciting new projects! 💻", user_id=1),
            Post(content="Beautiful sunset today 🌅", user_id=3),
            Post(content="Learning Flask is so much fun! 🐍", user_id=2)
        ]
        
        for post in posts:
            db.session.add(post)
        
        db.session.commit()
        
        # Add some sample likes
        likes = [
            Like(user_id=2, post_id=1, is_like=True),
            Like(user_id=3, post_id=1, is_like=True),
            Like(user_id=1, post_id=2, is_like=True),
            Like(user_id=3, post_id=3, is_like=True),
            Like(user_id=1, post_id=4, is_like=True),
            Like(user_id=2, post_id=5, is_like=False)  # A dislike
        ]
        
        for like in likes:
            db.session.add(like)
        
        db.session.commit()
        
        print("Database setup complete!")
        print("Sample users created:")
        print("- Username: john_doe, Password: password123")
        print("- Username: jane_smith, Password: password123") 
        print("- Username: bob_wilson, Password: password123")

if __name__ == '__main__':
    setup_database()
