from flask import render_template, url_for, flash, redirect, request, session, jsonify
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from app import app, db
from app.models import User, Category, Announcement, Message
from app.forms import LoginForm, RegistrationForm, CreateAnnouncementForm

@app.before_request
def require_login():
    open_routes = ["login", "register", "static"]
    if request.endpoint and request.endpoint not in open_routes and not current_user.is_authenticated:
        return redirect(url_for("login", next=request.path))

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("home"))  # Якщо вже увійшов - на головну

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
    # Отримуємо всі категорії та оголошення з бази даних
    categories = Category.query.all()
    announcements = Announcement.query.all()
    return render_template("home.html", categories=categories, announcements=announcements)

@app.route("/create_ad", methods=["GET", "POST"])
@login_required
def create_announcement():
    form = CreateAnnouncementForm()

    # Заповнюємо список категорій
    form.category.choices = [(category.id, category.name) for category in Category.query.all()]

    # Перевіряємо кількість оголошень користувача
    user_announcements_count = Announcement.query.filter_by(user_id=current_user.id).count()
    if user_announcements_count >= 3:
        flash("Ви досягли максимальної кількості оголошень (3). Видаліть одне з існуючих, щоб створити нове.", "warning")
        return redirect(url_for("profile"))

    if form.validate_on_submit():
        # Створюємо нове оголошення
        announcement = Announcement(
            title=form.title.data,
            description=form.description.data,
            category_id=form.category.data,
            user_id=current_user.id
        )
        db.session.add(announcement)
        db.session.commit()

        flash("Оголошення успішно створено!", "success")
        return redirect(url_for("home"))

    return render_template("create_ad.html", form=form)



@app.route("/announcement/<int:announcement_id>")
def announcement_details(announcement_id):
    announcement = Announcement.query.get_or_404(announcement_id)
    return render_template("ad_detail.html", announcement=announcement)

@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html", user=current_user)

@app.route("/chat")
@login_required
def chat():
    # Отримуємо список користувачів, з якими був діалог (виключаючи себе)
    users = db.session.query(User).join(
        Message, (Message.sender_id == User.id) | (Message.receiver_id == User.id)
    ).filter(
        ((Message.sender_id == current_user.id) | (Message.receiver_id == current_user.id)) &
        (User.id != current_user.id)  # Виключаємо поточного користувача
    ).group_by(User.id).all()

    # Додаємо останнє повідомлення для кожного користувача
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
    # Отримуємо повідомлення між поточним користувачем та вибраним користувачем
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.sent_at.asc()).all()

    # Отримуємо інформацію про вибраного користувача
    user = User.query.get_or_404(user_id)

    return render_template("chat_with_user.html", messages=messages, user=user)
@app.route("/send_message", methods=["POST"])
@login_required
def send_message():
    data = request.get_json()

    # Логування отриманих даних для відладки
    print("Отримані дані:", data)

    if not data:
        return jsonify({"error": "Немає даних у запиті"}), 400

    receiver_id = data.get("receiver_id")
    message_text = data.get("message")

    if not receiver_id or not message_text:
        return jsonify({"error": "Необхідно вказати receiver_id та message"}), 400

    # Перевірка, чи існує отримувач
    receiver = User.query.get(receiver_id)
    if not receiver:
        return jsonify({"error": "Отримувача не знайдено"}), 404

    # Створюємо нове повідомлення
    message = Message(
        sender_id=current_user.id,
        receiver_id=receiver_id,
        message=message_text
    )
    db.session.add(message)
    db.session.commit()

    return jsonify({"success": True})

@app.route("/delete_announcement/<int:announcement_id>", methods=["POST"])
@login_required
def delete_announcement(announcement_id):
    announcement = Announcement.query.get_or_404(announcement_id)

    # Перевіряємо, чи оголошення належить поточному користувачу
    if announcement.user_id != current_user.id:
        flash("Ви не можете видалити це оголошення.", "danger")
        return redirect(url_for("profile"))

    # Видаляємо оголошення
    db.session.delete(announcement)
    db.session.commit()

    flash("Оголошення успішно видалено!", "success")
    return redirect(url_for("profile"))