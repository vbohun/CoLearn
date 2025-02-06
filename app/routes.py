from flask import render_template, url_for, flash, redirect, request, session
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from app import app, db
from app.models import User
from app.forms import LoginForm, RegistrationForm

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
def home():
    return render_template("home.html")
