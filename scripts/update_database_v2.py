from app import app, db, User, Post, Like, Reply, Notification, Report, Subscription, Media
from werkzeug.security import generate_password_hash

def update_database():
    """Update the database with new tables and features"""
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Update existing users with default values
        users = User.query.all()
        for user in users:
            if not hasattr(user, 'is_admin') or user.is_admin is None:
                user.is_admin = False
            if not user.avatar:
                user.avatar = 'default-avatar.png'
            if not user.bio:
                user.bio = ''
        
        # Add some sample subscriptions
        if User.query.count() >= 3 and not Subscription.query.first():
            sample_subscriptions = [
                Subscription(follower_id=1, following_id=2),
                Subscription(follower_id=1, following_id=3),
                Subscription(follower_id=2, following_id=3),
                Subscription(follower_id=3, following_id=1),
            ]
            
            for subscription in sample_subscriptions:
                db.session.add(subscription)
        
        db.session.commit()
        print("Database updated successfully!")
        print("New features added:")
        print("- Admin functionality")
        print("- Notifications system")
        print("- Report system")
        print("- Subscription system")
        print("- Media uploads")
        print("- Rounded interface design")

if __name__ == '__main__':
    update_database()
