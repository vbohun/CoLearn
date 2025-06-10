from datetime import datetime
from flask import render_template, url_for, flash, redirect, request, session, jsonify
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from app import app, db
from app.models import User, Category, Announcement, Message
from functools import wraps
from app.forms import LoginForm, RegistrationForm, CreateAnnouncementForm, EditProfileForm
import cloudinary.uploader
from flask_socketio import emit, join_room, leave_room
from app import socketio


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('You need to log in first.', 'danger')
            return redirect(url_for('login'))
        if current_user.role != 'admin':
            flash('Access denied: Admins only!', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function
@app.before_request

def require_login():
    open_routes = ["login", "register", "static"]
    if request.endpoint and request.endpoint not in open_routes and not current_user.is_authenticated:
        return redirect(url_for("login", next=request.path))

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home"))  # If already logged in - to the home page

    form = LoginForm()
    if form.validate_on_submit():
        print(f"Form data: Email - {form.email.data}, Password - {form.password.data}")
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            print(f"User found: {user.username}, {user.email}")
            if check_password_hash(user.password_hash, form.password.data):
                print(f"Password check passed")
                session.permanent = True
                login_user(user)
                flash("Login successful!", "success")
                next_page = request.args.get("next")
                return redirect(next_page or url_for("home"))
            else:
                print("Incorrect password")
                flash("Invalid email or password", "danger")
        else:
            print("User not found")
            flash("Invalid email or password", "danger")

    return render_template("login.html", form=form)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("home"))

    form = RegistrationForm()
    if form.validate_on_submit():
        # Перевірка, чи існує користувач з таким email
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash('Email already registered. Please use a different email.', 'danger')
            return redirect(url_for('register'))

        # Перевірка, чи існує користувач з таким іменем
        existing_username = User.query.filter_by(username=form.username.data).first()
        if existing_username:
            flash('Username already taken. Please choose a different one.', 'danger')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(form.password.data)
        user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=hashed_password,
            profile_picture="https://res.cloudinary.com/dbmj1gkjv/image/upload/v1745330667/xs5jiqhh1ajj6zk5znxd.jpg",
            role='user'
        )

        db.session.add(user)
        db.session.commit()
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html", form=form)

@app.route("/")
@login_required
def home():
    # Get the page number from query parameters (default is 1)
    page = request.args.get('page', 1, type=int)
    
    # Get the category from query parameters
    category = request.args.get('category')
    
    # Get the search text from query parameters
    query = request.args.get('query')
    
    # If there's a search query, filter announcements by title
    if query:
        announcements = Announcement.query.filter(Announcement.title.ilike(f'%{query}%')).paginate(page=page, per_page=12)
    elif category:
        announcements = Announcement.query.filter_by(category_id=category).paginate(page=page, per_page=6)
    else:
        announcements = Announcement.query.paginate(page=page, per_page=12)
    
    # Get all categories to display in the sidebar
    categories = Category.query.all()

    return render_template("home.html", categories=categories, announcements=announcements, user=current_user, query=query)

@app.route("/create_ad", methods=["GET", "POST"])
@login_required
def create_announcement():
    form = CreateAnnouncementForm()

    # Populate the category list
    form.category.choices = [(category.id, category.name) for category in Category.query.all()]

    # Check the number of user announcements
    user_announcements_count = Announcement.query.filter_by(user_id=current_user.id).count()
    if user_announcements_count >= 3:
        flash("You have reached the maximum number of announcements (3). Delete one of your existing announcements to create a new one.", "warning")
        return redirect(url_for("profile"))

    if form.validate_on_submit():
        # Create a new announcement
        announcement = Announcement(
            title=form.title.data,
            description=form.description.data,
            category_id=form.category.data,
            user_id=current_user.id
        )
        db.session.add(announcement)
        db.session.commit()

        flash("Announcement successfully created!", "success")
        return redirect(url_for("home"))

    return render_template("create_ad.html", form=form, user=current_user)

@app.route("/announcement/<int:announcement_id>")
def announcement_details(announcement_id):
    announcement = Announcement.query.get_or_404(announcement_id)
    return render_template("ad_detail.html", announcement=announcement, user=current_user)

@app.route("/profile")
@app.route("/profile/<int:user_id>")
@login_required
def profile(user_id=None):
    # Якщо user_id не вказано, показуємо профіль поточного користувача
    user_to_show = current_user if user_id is None else User.query.get_or_404(user_id)
    return render_template("profile.html", user=user_to_show)


@app.route("/profile/<int:user_id>")
@login_required
def profile_view(user_id):
    user = User.query.get_or_404(user_id)
    return render_template("profile_view.html", user=user)

@app.route("/chat")
@login_required
def chat():
    # Get list of users with whom current user has chatted
    users = db.session.query(User).join(
        Message, (Message.sender_id == User.id) | (Message.receiver_id == User.id)
    ).filter(
        ((Message.sender_id == current_user.id) | (Message.receiver_id == current_user.id)) &
        (User.id != current_user.id)
    ).group_by(User.id).all()

    # Add last message for each user
    for user in users:
        last_message = Message.query.filter(
            ((Message.sender_id == current_user.id) & (Message.receiver_id == user.id)) |
            ((Message.sender_id == user.id) & (Message.receiver_id == current_user.id))
        ).order_by(Message.sent_at.desc()).first()
        user.last_message = last_message

    return render_template("chat.html", users=users)

@app.route("/chat/<int:user_id>")
@login_required
def chat_with_user(user_id):
    # Get the other user
    other_user = User.query.get_or_404(user_id)
    
    # Get messages between current user and other user
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.sent_at.asc()).all()

    return render_template("chat_with_user.html", 
                         messages=messages, 
                         user=other_user,
                         current_user_id=current_user.id)

# SocketIO Handlers
@socketio.on('connect')
def handle_connect():
    if current_user.is_authenticated:
        join_room(f'user_{current_user.id}')
        emit('status', {'msg': f'{current_user.username} has connected'}, broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    if current_user.is_authenticated:
        leave_room(f'user_{current_user.id}')
        emit('status', {'msg': f'{current_user.username} has disconnected'}, broadcast=True)

@socketio.on('join_chat')
def handle_join_chat(data):
    other_user_id = data['user_id']
    room = get_chat_room(current_user.id, other_user_id)
    join_room(room)
    emit('status', {'msg': f'Joined chat with user {other_user_id}'})

@socketio.on('send_message')
def handle_send_message(data):
    receiver_id = data['receiver_id']
    message_text = data['message']
    
    # Save message to database
    new_message = Message(
        sender_id=current_user.id,
        receiver_id=receiver_id,
        message=message_text,
        sent_at=datetime.now()
    )
    db.session.add(new_message)
    db.session.commit()
    
    # Prepare data to send
    message_data = {
        'sender_id': current_user.id,
        'sender_name': current_user.username,
        'receiver_id': receiver_id,
        'message': message_text,
        'sent_at': new_message.sent_at.strftime('%Y-%m-%d %H:%M')
    }
    
    # Send to both users
    room = get_chat_room(current_user.id, receiver_id)
    emit('receive_message', message_data, room=room)

def get_chat_room(user1_id, user2_id):
    """Generate a consistent room name for a chat between two users"""
    ids = sorted([user1_id, user2_id])
    return f'chat_{ids[0]}_{ids[1]}'

@app.route("/delete_announcement/<int:announcement_id>", methods=["POST"])
@login_required
def delete_announcement(announcement_id):
    announcement = Announcement.query.get_or_404(announcement_id)

    # Check if the announcement belongs to the current user
    if announcement.user_id != current_user.id:
        flash("You cannot delete this announcement.", "danger")
        return redirect(url_for("profile"))

    # Delete the announcement
    db.session.delete(announcement)
    db.session.commit()

    flash("Announcement successfully deleted!", "success")
    return redirect(url_for("profile"))

@app.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = EditProfileForm()

    if form.validate_on_submit():
        # Update the username
        if form.username.data != current_user.username:
            # Check if the username is unique
            existing_user = User.query.filter_by(username=form.username.data).first()
            if existing_user:
                flash('This username is already taken. Please choose another one.', 'danger')
                return redirect(url_for('edit_profile'))
            current_user.username = form.username.data

        # Update the bio
        current_user.bio = form.bio.data

        # Update the profile picture
        if form.profile_picture.data:
            # Upload the photo to Cloudinary
            file = form.profile_picture.data
            result = cloudinary.uploader.upload(file)
            current_user.profile_picture = result['secure_url']  # Update the photo URL
        else:
            # If no photo is uploaded, set the default photo
            current_user.profile_picture = "https://res.cloudinary.com/dbmj1gkjv/image/upload/v1745330667/xs5jiqhh1ajj6zk5znxd.jpg"

        # Save changes to the database
        db.session.commit()
        flash('Profile successfully updated!', 'success')
        return redirect(url_for('profile'))

    # Populate the form with current user data
    form.username.data = current_user.username
    form.bio.data = current_user.bio

    return render_template('edit_profile.html', form=form, user=current_user)
@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    users = User.query.all()
    posts = Announcement.query.all()
    return render_template('admin_dashboard.html', users=users, posts=posts)


@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot delete yourself!", "danger")
        return redirect(url_for('admin_dashboard'))
    
    db.session.delete(user)
    db.session.commit()
    flash('User deleted successfully.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_post/<int:post_id>', methods=['POST'])
@login_required
@admin_required
def delete_post(post_id):
    post = Announcement.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    flash('Post deleted successfully.', 'success')
    return redirect(url_for('admin_dashboard'))
    


@app.route('/edit_message/<int:message_id>', methods=['POST'])
@login_required
def edit_message(message_id):
    message = Message.query.get_or_404(message_id)
    new_text = request.json.get('message')
    
    if message.sender_id != current_user.id:
        return jsonify({'success': False, 'error': 'Not authorized'}), 403
    
    if not new_text or len(new_text.strip()) == 0:
        return jsonify({'success': False, 'error': 'Message cannot be empty'}), 400
    
    message.message = new_text  # Просте оновлення тексту
    db.session.commit()
    
    return jsonify({'success': True})


@socketio.on('edit_message')
def handle_edit_message(data):
    message_id = data['message_id']
    new_text = data['message']
    
    message = Message.query.get(message_id)
    if message and message.sender_id == current_user.id:
        message.message = new_text  # Просте оновлення
        db.session.commit()
        
        emit('message_edited', {
            'message_id': message_id,
            'new_text': new_text
        }, room=get_chat_room(current_user.id, message.receiver_id))
online_users = {}

@socketio.on('user_online')
def handle_user_online():
    if current_user.is_authenticated:
        online_users[current_user.id] = datetime.now()
        emit('user_status', {'user_id': current_user.id, 'status': 'online'}, broadcast=True)

@socketio.on('user_offline')
def handle_user_offline():
    if current_user.is_authenticated and current_user.id in online_users:
        del online_users[current_user.id]
        emit('user_status', {'user_id': current_user.id, 'status': 'offline'}, broadcast=True)

@socketio.on('check_status')
def handle_check_status(data):
    user_id = data['user_id']
    is_online = user_id in online_users
    emit('user_status', {'user_id': user_id, 'status': 'online' if is_online else 'offline'})

@socketio.on('typing')
def handle_typing(data):
    emit('typing_indicator', {
        'sender_id': current_user.id,
        'receiver_id': data['receiver_id'],
        'is_typing': data['is_typing']
    }, room=f"user_{data['receiver_id']}")

@socketio.on('connect')
def handle_connect():
    if current_user.is_authenticated:
        join_room(f'user_{current_user.id}')
        online_users[current_user.id] = datetime.now()
        emit('user_status', {'user_id': current_user.id, 'status': 'online'}, broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    if current_user.is_authenticated and current_user.id in online_users:
        del online_users[current_user.id]
        emit('user_status', {'user_id': current_user.id, 'status': 'offline'}, broadcast=True)