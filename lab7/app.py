from functools import wraps

from flask import Flask, flash, redirect, render_template, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import storage
from forms import LoginForm, RegisterForm

app = Flask(__name__)
app.config["SECRET_KEY"] = "lab7-secret-key-change-me"

storage.init_db()


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            flash("Для доступа к странице необходимо авторизоваться", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapper


@app.route("/")
def index():
    if "username" in session:
        return redirect(url_for("register"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "username" in session:
        return redirect(url_for("register"))

    form = LoginForm()
    if form.validate_on_submit():
        users = storage.load_users()
        key = storage.find_username(form.username.data)
        if key and check_password_hash(users[key]["password_hash"], form.password.data):
            users[key]["last_login"] = storage.now()
            storage.save_users(users)
            session["username"] = key
            flash(f"Добро пожаловать, {key}!", "success")
            return redirect(url_for("register"))
        flash("Неверное имя пользователя или пароль", "error")
    return render_template("login.html", form=form)


@app.route("/logout")
def logout():
    session.pop("username", None)
    flash("Вы вышли из системы", "success")
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
@login_required
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        users = storage.load_users()
        users[form.username.data] = {
            "password_hash": generate_password_hash(form.password.data),
            "registered_at": storage.now(),
            "last_login": None,
            "created_by": session["username"],
        }
        storage.save_users(users)
        flash(f"Пользователь «{form.username.data}» успешно создан", "success")
        return redirect(url_for("register"))
    return render_template("register.html", form=form, users=storage.load_users())


if __name__ == "__main__":
    app.run(debug=True)