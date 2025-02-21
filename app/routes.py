from datetime import datetime
from flask import render_template, url_for, flash, redirect, request, session, jsonify
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from app import app, db
from app.models import User, Category, Announcement, Message
from functools import wraps
from app.forms import LoginForm, RegistrationForm, CreateAnnouncementForm, EditProfileForm
import cloudinary.uploader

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
        hashed_password = generate_password_hash(form.password.data)
        user = User(username=form.username.data, email=form.email.data, password_hash=hashed_password)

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
@login_required
def profile():
    return render_template("profile.html", user=current_user)

@app.route("/chat")
@login_required
def chat():
    # Get the list of users with whom there was a conversation (excluding oneself)
    users = db.session.query(User).join(
        Message, (Message.sender_id == User.id) | (Message.receiver_id == User.id)
    ).filter(
        ((Message.sender_id == current_user.id) | (Message.receiver_id == current_user.id)) &
        (User.id != current_user.id)  # Exclude the current user
    ).group_by(User.id).all()

    # Add the last message for each user
    for user in users:
        last_message = Message.query.filter(
            ((Message.sender_id == current_user.id) & (Message.receiver_id == user.id)) |
            ((Message.sender_id == user.id) & (Message.receiver_id == current_user.id))
        ).order_by(Message.sent_at.desc()).first()
        user.last_message = last_message

    return render_template("chat.html", users=users, user=current_user)

@app.route("/chat/<int:user_id>")
@login_required
def chat_with_user(user_id):
    # Get messages between the current user and the selected user
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.sent_at.asc()).all()

    # Get information about the selected user
    user = User.query.get_or_404(user_id)

    return render_template("chat_with_user.html", messages=messages, user=user)


#-22--2-2-2-2-2-2-22-2-
@app.route('/send_message', methods=['POST'])
def send_message():
    data = request.get_json()
    receiver_id = data.get('receiver_id')
    message = data.get('message')

    if receiver_id and message:
        new_message = Message(sender=current_user, receiver_id=receiver_id, message=message, sent_at=datetime.now())
        db.session.add(new_message)
        db.session.commit()
        return jsonify({"success": True})
    return jsonify({"success": False})

@app.route('/get_messages', methods=['GET'])
def get_messages():
    messages = Message.query.filter(
        (Message.sender == current_user) | (Message.receiver_id == current_user.id)
    ).order_by(Message.sent_at.asc()).all()

    message_data = [{
        'sender': message.sender.username,  # передаємо ім'я відправника
        'message': message.message,
        'sent_at': message.sent_at.strftime('%Y-%m-%d %H:%M')
    } for message in messages]

    return jsonify({'messages': message_data})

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
            current_user.profile_picture = "https://res.cloudinary.com/dbmj1gkjv/image/upload/f_auto,q_auto/default"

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
    
