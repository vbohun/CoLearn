from flask import render_template, url_for, flash, redirect
from app import app, db
from app.forms import RegistrationForm
from app.models import User
from werkzeug.security import generate_password_hash
from flask import render_template, redirect, url_for, flash
from app.forms import LoginForm

@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        flash("Вхід успішний!", "success")
        return redirect(url_for("index"))  # Замініть "index" на потрібну сторінку після входу
    return render_template("login.html", title="Вхід", form=form)

# Сторінка реєстрації
@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegistrationForm()

    if form.validate_on_submit():
        # Fix: use form.username.data instead of form.name.data
        hashed_password = generate_password_hash(form.password.data)
        user = User(username=form.username.data,  # Corrected here
                    email=form.email.data,
                    password_hash=hashed_password)

        db.session.add(user)
        db.session.commit()
        return redirect(url_for("login"))

    return render_template("register.html", form=form)