from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, g
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
import os
import uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///social_network.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'avi', 'mov', 'mp3', 'wav', 'ogg'}

# Create upload directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    avatar = db.Column(db.String(120), default='default-avatar.png')
    bio = db.Column(db.Text, default='')
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    posts = db.relationship('Post', backref='author', lazy=True)
    likes = db.relationship('Like', backref='user', lazy=True)
    replies = db.relationship('Reply', backref='author', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True)
    reports_made = db.relationship('Report', foreign_keys='Report.reporter_id', backref='reporter', lazy=True)
    
    # Subscription relationships
    following = db.relationship('Subscription', foreign_keys='Subscription.follower_id', backref='follower', lazy=True)
    followers = db.relationship('Subscription', foreign_keys='Subscription.following_id', backref='followed', lazy=True)
    
    def is_following(self, user):
        return Subscription.query.filter_by(follower_id=self.id, following_id=user.id).first() is not None
    
    def follower_count(self):
        return Subscription.query.filter_by(following_id=self.id).count()
    
    def following_count(self):
        return Subscription.query.filter_by(follower_id=self.id).count()

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    edited_at = db.Column(db.DateTime)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    likes = db.relationship('Like', backref='post', lazy=True, cascade='all, delete-orphan')
    replies = db.relationship('Reply', backref='post', lazy=True, cascade='all, delete-orphan')
    media = db.relationship('Media', backref='post', lazy=True, cascade='all, delete-orphan')
    reports = db.relationship('Report', backref='post', lazy=True, cascade='all, delete-orphan')
    
    def like_count(self):
        return Like.query.filter_by(post_id=self.id, is_like=True).count()
    
    def dislike_count(self):
        return Like.query.filter_by(post_id=self.id, is_like=False).count()
    
    def reply_count(self):
        return Reply.query.filter_by(post_id=self.id).count()
    
    def user_reaction(self, user_id):
        like = Like.query.filter_by(post_id=self.id, user_id=user_id).first()
        if like:
            return 'like' if like.is_like else 'dislike'
        return None

class Media(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(120), nullable=False)
    media_type = db.Column(db.String(20), nullable=False)  # 'image', 'video', 'audio'
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)

class Reply(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)

class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    is_like = db.Column(db.Boolean, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'post_id', name='unique_user_post_like'),)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # 'like', 'reply', 'report'
    message = db.Column(db.Text, nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    reporter_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    is_resolved = db.Column(db.Boolean, default=False)

class Subscription(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    follower_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    following_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('follower_id', 'following_id', name='unique_subscription'),)

# Language support
LANGUAGES = {
    'en': {
        'home': 'Home',
        'all_posts': 'All Posts',
        'subscriptions': 'Subscriptions',
        'profile': 'Profile',
        'edit_profile': 'Edit Profile',
        'logout': 'Logout',
        'login': 'Login',
        'register': 'Register',
        'post': 'Post',
        'reply': 'Reply',
        'edit': 'Edit',
        'delete': 'Delete',
        'save': 'Save',
        'cancel': 'Cancel',
        'welcome': 'Welcome',
        'whats_on_mind': "What's on your mind?",
        'share_thoughts': 'Share your thoughts...',
        'no_posts': 'No posts yet',
        'be_first': 'Be the first to share something!',
        'posts': 'Posts',
        'replies': 'Replies',
        'likes': 'Likes',
        'joined': 'Joined',
        'bio': 'Bio',
        'username': 'Username',
        'email': 'Email',
        'password': 'Password',
        'new_password': 'New Password',
        'avatar': 'Avatar',
        'update_profile': 'Update Profile',
        'reply_to': 'Reply to',
        'edited': 'edited',
        'follow': 'Follow',
        'unfollow': 'Unfollow',
        'followers': 'Followers',
        'following': 'Following',
        'notifications': 'Notifications',
        'report': 'Report',
        'report_post': 'Report Post',
        'admin_panel': 'Admin Panel',
        'add_media': 'Add Media',
        'no_notifications': 'No notifications yet'
    },
    'ru': {
        'home': 'Главная',
        'all_posts': 'Все посты',
        'subscriptions': 'Подписки',
        'profile': 'Профиль',
        'edit_profile': 'Редактировать профиль',
        'logout': 'Выйти',
        'login': 'Войти',
        'register': 'Регистрация',
        'post': 'Опубликовать',
        'reply': 'Ответить',
        'edit': 'Редактировать',
        'delete': 'Удалить',
        'save': 'Сохранить',
        'cancel': 'Отмена',
        'welcome': 'Добро пожаловать',
        'whats_on_mind': 'О чём думаете?',
        'share_thoughts': 'Поделитесь своими мыслями...',
        'no_posts': 'Пока нет постов',
        'be_first': 'Будьте первым, кто что-то опубликует!',
        'posts': 'Посты',
        'replies': 'Ответы',
        'likes': 'Лайки',
        'joined': 'Присоединился',
        'bio': 'О себе',
        'username': 'Имя пользователя',
        'email': 'Email',
        'password': 'Пароль',
        'new_password': 'Новый пароль',
        'avatar': 'Аватар',
        'update_profile': 'Обновить профиль',
        'reply_to': 'Ответить на',
        'edited': 'изменено',
        'follow': 'Подписаться',
        'unfollow': 'Отписаться',
        'followers': 'Подписчики',
        'following': 'Подписки',
        'notifications': 'Уведомления',
        'report': 'Пожаловаться',
        'report_post': 'Пожаловаться на пост',
        'admin_panel': 'Админ панель',
        'add_media': 'Добавить медиа',
        'no_notifications': 'Пока нет уведомлений'
    }
}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_media_type(filename):
    ext = filename.rsplit('.', 1)[1].lower()
    if ext in ['png', 'jpg', 'jpeg', 'gif']:
        return 'image'
    elif ext in ['mp4', 'avi', 'mov']:
        return 'video'
    elif ext in ['mp3', 'wav', 'ogg']:
        return 'audio'
    return 'unknown'

@app.before_request
def before_request():
    g.lang = session.get('language', 'en')
    g.text = LANGUAGES.get(g.lang, LANGUAGES['en'])

@app.route('/set_language/<language>')
def set_language(language):
    if language in LANGUAGES:
        session['language'] = language
    return redirect(request.referrer or url_for('index'))

# Routes
@app.route('/')
@app.route('/feed/<feed_type>')
def index(feed_type='all'):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if feed_type == 'subscriptions':
        # Get posts from followed users
        following_ids = [sub.following_id for sub in Subscription.query.filter_by(follower_id=session['user_id']).all()]
        if following_ids:
            posts = Post.query.filter(Post.user_id.in_(following_ids)).order_by(Post.timestamp.desc()).all()
        else:
            posts = []
    else:
        posts = Post.query.order_by(Post.timestamp.desc()).all()
    
    return render_template('index.html', posts=posts, feed_type=feed_type)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists!')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered!')
            return render_template('register.html')
        
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful!')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password!')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/create_post', methods=['POST'])
def create_post():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    content = request.form['content']
    if content:
        post = Post(content=content, user_id=session['user_id'])
        db.session.add(post)
        db.session.flush()  # Get the post ID
        
        # Handle media uploads
        if 'media' in request.files:
            files = request.files.getlist('media')
            for file in files:
                if file and file.filename != '' and allowed_file(file.filename):
                    filename = str(uuid.uuid4()) + '.' + file.filename.rsplit('.', 1)[1].lower()
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    
                    media = Media(
                        filename=filename,
                        media_type=get_media_type(filename),
                        post_id=post.id
                    )
                    db.session.add(media)
        
        db.session.commit()
        flash('Post created successfully!')
    
    return redirect(url_for('index'))

@app.route('/like_post', methods=['POST'])
def like_post():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.get_json()
    post_id = data['post_id']
    action = data['action']
    
    existing_like = Like.query.filter_by(user_id=session['user_id'], post_id=post_id).first()
    
    if existing_like:
        if (existing_like.is_like and action == 'like') or (not existing_like.is_like and action == 'dislike'):
            db.session.delete(existing_like)
        else:
            existing_like.is_like = (action == 'like')
            existing_like.timestamp = datetime.utcnow()
    else:
        new_like = Like(user_id=session['user_id'], post_id=post_id, is_like=(action == 'like'))
        db.session.add(new_like)
        
        # Create notification for post author
        post = Post.query.get(post_id)
        if post.user_id != session['user_id']:  # Don't notify yourself
            liker = User.query.get(session['user_id'])
            post_preview = post.content[:50] + '...' if len(post.content) > 50 else post.content
            message = f"{liker.username} {'liked' if action == 'like' else 'disliked'} your post: \"{post_preview}\""
            
            notification = Notification(
                user_id=post.user_id,
                type='like',
                message=message,
                post_id=post_id
            )
            db.session.add(notification)
    
    db.session.commit()
    
    post = Post.query.get(post_id)
    return jsonify({
        'likes': post.like_count(),
        'dislikes': post.dislike_count(),
        'user_reaction': post.user_reaction(session['user_id'])
    })

@app.route('/follow_user', methods=['POST'])
def follow_user():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.get_json()
    user_to_follow_id = data['user_id']
    
    if user_to_follow_id == session['user_id']:
        return jsonify({'error': 'Cannot follow yourself'}), 400
    
    existing_subscription = Subscription.query.filter_by(
        follower_id=session['user_id'], 
        following_id=user_to_follow_id
    ).first()
    
    if existing_subscription:
        db.session.delete(existing_subscription)
        is_following = False
    else:
        subscription = Subscription(follower_id=session['user_id'], following_id=user_to_follow_id)
        db.session.add(subscription)
        is_following = True
    
    db.session.commit()
    
    user = User.query.get(user_to_follow_id)
    return jsonify({
        'is_following': is_following,
        'follower_count': user.follower_count()
    })

@app.route('/profile/<username>')
def profile(username):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.filter_by(username=username).first_or_404()
    posts = Post.query.filter_by(user_id=user.id).order_by(Post.timestamp.desc()).all()
    return render_template('profile.html', user=user, posts=posts)

@app.route('/edit_profile', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        bio = request.form['bio']
        new_password = request.form.get('new_password')
        
        existing_user = User.query.filter_by(username=username).first()
        if existing_user and existing_user.id != user.id:
            flash('Username already taken!')
            return render_template('edit_profile.html', user=user)
        
        if 'avatar' in request.files:
            file = request.files['avatar']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = str(uuid.uuid4()) + '.' + file.filename.rsplit('.', 1)[1].lower()
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                user.avatar = filename
        
        user.username = username
        user.email = email
        user.bio = bio
        
        if new_password:
            user.password_hash = generate_password_hash(new_password)
        
        db.session.commit()
        session['username'] = username
        flash('Profile updated successfully!')
        return redirect(url_for('profile', username=username))
    
    return render_template('edit_profile.html', user=user)

@app.route('/admin_edit_profile/<int:user_id>', methods=['GET', 'POST'])
def admin_edit_profile(user_id):
    if 'user_id' not in session or not session.get('is_admin'):
        flash('Access denied!')
        return redirect(url_for('index'))
    
    user = User.query.get_or_404(user_id)
    
    if request.method == 'POST':
        user.username = request.form['username']
        user.email = request.form['email']
        user.bio = request.form['bio']
        user.is_admin = 'is_admin' in request.form
        
        new_password = request.form.get('new_password')
        if new_password:
            user.password_hash = generate_password_hash(new_password)
        
        db.session.commit()
        flash(f'User {user.username} updated successfully!')
        return redirect(url_for('admin_panel'))
    
    return render_template('admin_edit_profile.html', user=user)

@app.route('/edit_post/<int:post_id>', methods=['GET', 'POST'])
def edit_post(post_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    post = Post.query.get_or_404(post_id)
    
    if post.user_id != session['user_id'] and not session.get('is_admin'):
        flash('You can only edit your own posts!')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        content = request.form['content']
        if content:
            post.content = content
            post.edited_at = datetime.utcnow()
            db.session.commit()
            flash('Post updated successfully!')
        return redirect(url_for('index'))
    
    return render_template('edit_post.html', post=post)

@app.route('/delete_post/<int:post_id>', methods=['POST'])
def delete_post(post_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    post = Post.query.get_or_404(post_id)
    
    if post.user_id != session['user_id'] and not session.get('is_admin'):
        flash('You can only delete your own posts!')
        return redirect(url_for('index'))
    
    db.session.delete(post)
    db.session.commit()
    flash('Post deleted successfully!')
    return redirect(url_for('index'))

@app.route('/reply_to_post', methods=['POST'])
def reply_to_post():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    post_id = request.form['post_id']
    content = request.form['content']
    
    if content:
        reply = Reply(content=content, user_id=session['user_id'], post_id=post_id)
        db.session.add(reply)
        
        # Create notification for post author
        post = Post.query.get(post_id)
        if post.user_id != session['user_id']:
            replier = User.query.get(session['user_id'])
            post_preview = post.content[:50] + '...' if len(post.content) > 50 else post.content
            message = f"{replier.username} replied to your post: \"{post_preview}\""
            
            notification = Notification(
                user_id=post.user_id,
                type='reply',
                message=message,
                post_id=post_id
            )
            db.session.add(notification)
        
        db.session.commit()
        flash('Reply posted successfully!')
    
    return redirect(url_for('index'))

@app.route('/get_replies/<int:post_id>')
def get_replies(post_id):
    replies = Reply.query.filter_by(post_id=post_id).order_by(Reply.timestamp.asc()).all()
    replies_data = []
    for reply in replies:
        replies_data.append({
            'id': reply.id,
            'content': reply.content,
            'author': reply.author.username,
            'avatar': reply.author.avatar,
            'timestamp': reply.timestamp.strftime('%B %d, %Y at %I:%M %p')
        })
    return jsonify(replies_data)

@app.route('/notifications')
def notifications():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    notifications = Notification.query.filter_by(user_id=session['user_id']).order_by(Notification.timestamp.desc()).all()
    return render_template('notifications.html', notifications=notifications)

@app.route('/mark_notification_read/<int:notification_id>')
def mark_notification_read(notification_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    notification = Notification.query.get_or_404(notification_id)
    if notification.user_id == session['user_id']:
        notification.is_read = True
        db.session.commit()
        
        if notification.post_id:
            return redirect(url_for('view_post', post_id=notification.post_id))
    
    return redirect(url_for('notifications'))

@app.route('/view_post/<int:post_id>')
def view_post(post_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    post = Post.query.get_or_404(post_id)
    return render_template('view_post.html', post=post)

@app.route('/report_post', methods=['POST'])
def report_post():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    post_id = request.form['post_id']
    reason = request.form['reason']
    
    # Check if user already reported this post
    existing_report = Report.query.filter_by(post_id=post_id, reporter_id=session['user_id']).first()
    if existing_report:
        flash('You have already reported this post!')
        return redirect(url_for('index'))
    
    report = Report(post_id=post_id, reporter_id=session['user_id'], reason=reason)
    db.session.add(report)
    
    # Notify admin
    admin = User.query.filter_by(is_admin=True).first()
    if admin:
        post = Post.query.get(post_id)
        reporter = User.query.get(session['user_id'])
        post_preview = post.content[:50] + '...' if len(post.content) > 50 else post.content
        message = f"New report from {reporter.username} on post: \"{post_preview}\" - Reason: {reason}"
        
        notification = Notification(
            user_id=admin.id,
            type='report',
            message=message,
            post_id=post_id
        )
        db.session.add(notification)
    
    db.session.commit()
    flash('Report submitted successfully!')
    return redirect(url_for('index'))

@app.route('/admin_panel')
def admin_panel():
    if 'user_id' not in session or not session.get('is_admin'):
        flash('Access denied!')
        return redirect(url_for('index'))
    
    users = User.query.all()
    reports = Report.query.filter_by(is_resolved=False).order_by(Report.timestamp.desc()).all()
    return render_template('admin_panel.html', users=users, reports=reports)

@app.route('/resolve_report/<int:report_id>')
def resolve_report(report_id):
    if 'user_id' not in session or not session.get('is_admin'):
        flash('Access denied!')
        return redirect(url_for('index'))
    
    report = Report.query.get_or_404(report_id)
    report.is_resolved = True
    db.session.commit()
    flash('Report resolved!')
    return redirect(url_for('admin_panel'))

@app.route('/get_unread_notifications_count')
def get_unread_notifications_count():
    if 'user_id' not in session:
        return jsonify({'count': 0})
    
    count = Notification.query.filter_by(user_id=session['user_id'], is_read=False).count()
    return jsonify({'count': count})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
