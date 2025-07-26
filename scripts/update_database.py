from app import app, db, User, Post, Like, Reply
from werkzeug.security import generate_password_hash

def update_database():
    """Update the database with new fields and sample data"""
    with app.app_context():
        # Create all tables (this will add new columns)
        db.create_all()
        
        # Update existing users with default values
        users = User.query.all()
        for user in users:
            if not user.avatar:
                user.avatar = 'default-avatar.png'
            if not user.bio:
                user.bio = ''
        
        # Add some sample replies
        posts = Post.query.all()
        if posts and not Reply.query.first():
            sample_replies = [
                Reply(content="Great post! Thanks for sharing.", user_id=2, post_id=1),
                Reply(content="I totally agree with this!", user_id=3, post_id=1),
                Reply(content="Interesting perspective!", user_id=1, post_id=2),
                Reply(content="Love this! ❤️", user_id=2, post_id=4),
            ]
            
            for reply in sample_replies:
                db.session.add(reply)
        
        db.session.commit()
        print("Database updated successfully!")

if __name__ == '__main__':
    update_database()
