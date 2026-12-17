from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import func
from werkzeug.security import check_password_hash, generate_password_hash

from forms import LoginForm, NameForm, PostForm, RegisterForm
from models import Category, Post, Tag, User, db

app = Flask(__name__)
app.config["SECRET_KEY"] = "lab8-secret-key-change-me"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///blog.db"  # файл появится в папке instance/
db.init_app(app)
CSRFProtect(app)


# ---------- вспомогательные функции ----------

def init_db():
    """Создаёт таблицы и тестовые данные при первом запуске."""
    db.create_all()
    if db.session.scalar(db.select(func.count(User.id))) == 0:
        admin = User(username="admin", password_hash=generate_password_hash("Admin#2026pass"), is_admin=True)
        general = Category(name="Общее")
        news = Category(name="Новости")
        flask_tag, py_tag = Tag(name="flask"), Tag(name="python")
        db.session.add_all(
            [
                admin, general, news,
                Post(title="Первая запись", body="Эту запись видят все посетители.",
                     author=admin, category=general, tags=[flask_tag, py_tag]),
                Post(title="Приватная запись", body="Эту запись видят только авторизованные.",
                     author=admin, category=news, tags=[py_tag], is_private=True),
            ]
        )
        db.session.commit()


def find_by_name(model, name):
    """Поиск по названию без учёта регистра.

    Сравнение делается в Python: SQLite умеет lower() только для латиницы,
    а названия категорий и тегов могут быть на русском.
    """
    key = name.casefold()
    for obj in db.session.scalars(db.select(model)):
        if obj.name.casefold() == key:
            return obj
    return None


def get_user(username):
    return db.session.scalar(db.select(User).where(func.lower(User.username) == username.lower()))


def get_or_create(model, name):
    obj = find_by_name(model, name)
    if obj is None:
        obj = model(name=name)
        db.session.add(obj)
        db.session.flush()
    return obj


def parse_tags(text):
    names, seen = [], set()
    for part in (text or "").split(","):
        name = part.strip()
        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    return [get_or_create(Tag, n) for n in names]


def can_edit(post):
    return g.user is not None and (g.user.is_admin or post.author_id == g.user.id)


@app.before_request
def load_user():
    uid = session.get("user_id")
    g.user = db.session.get(User, uid) if uid else None


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if g.user is None:
            flash("Для доступа к странице необходимо авторизоваться", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


# ---------- авторизация ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = get_user(form.username.data)
        if user and check_password_hash(user.password_hash, form.password.data):
            session["user_id"] = user.id
            flash(f"Добро пожаловать, {user.username}!", "success")
            return redirect(url_for("index"))
        flash("Неверное имя пользователя или пароль", "error")
    return render_template("login.html", form=form)


@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(username=form.username.data, password_hash=generate_password_hash(form.password.data))
        db.session.add(user)
        db.session.commit()
        session["user_id"] = user.id
        flash("Регистрация прошла успешно", "success")
        return redirect(url_for("index"))
    return render_template("register.html", form=form)


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("Вы вышли из системы", "success")
    return redirect(url_for("index"))


# ---------- посты ----------

@app.route("/")
def index():
    sel = {
        "category": request.args.get("category", type=int),
        "author": request.args.get("author", type=int),
        "tag": request.args.get("tag", type=int),
    }
    stmt = db.select(Post).order_by(Post.created_at.desc())
    if g.user is None:  # анонимам скрываем приватные записи
        stmt = stmt.where(Post.is_private.is_(False))
    if sel["category"]:
        stmt = stmt.where(Post.category_id == sel["category"])
    if sel["author"]:
        stmt = stmt.where(Post.author_id == sel["author"])
    if sel["tag"]:
        stmt = stmt.where(Post.tags.any(Tag.id == sel["tag"]))

    return render_template(
        "index.html",
        posts=db.session.scalars(stmt).all(),
        categories=db.session.scalars(db.select(Category).order_by(Category.name)).all(),
        tags=db.session.scalars(db.select(Tag).order_by(Tag.name)).all(),
        authors=db.session.scalars(db.select(User).order_by(User.username)).all(),
        sel=sel,
    )


@app.route("/post/<int:post_id>")
def post_view(post_id):
    post = db.get_or_404(Post, post_id)
    if post.is_private and g.user is None:
        flash("Эта запись доступна только авторизованным пользователям", "error")
        return redirect(url_for("login"))
    return render_template("post.html", post=post, can_edit=can_edit(post))


def category_choices():
    return [(c.id, c.name) for c in db.session.scalars(db.select(Category).order_by(Category.name))]


@app.route("/post/new", methods=["GET", "POST"])
@login_required
def post_new():
    form = PostForm()
    form.category_id.choices = category_choices()
    if not form.category_id.choices:
        flash("Сначала создайте хотя бы одну категорию", "error")
        return redirect(url_for("categories"))
    if form.validate_on_submit():
        post = Post(
            title=form.title.data.strip(),
            body=form.body.data,
            is_private=form.is_private.data,
            category_id=form.category_id.data,
            author_id=g.user.id,
            tags=parse_tags(form.tags_text.data),
        )
        db.session.add(post)
        db.session.commit()
        flash("Запись создана", "success")
        return redirect(url_for("post_view", post_id=post.id))
    return render_template("post_form.html", form=form, heading="Новая запись")


@app.route("/post/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def post_edit(post_id):
    post = db.get_or_404(Post, post_id)
    if not can_edit(post):
        abort(403)
    form = PostForm()
    form.category_id.choices = category_choices()
    if form.validate_on_submit():
        post.title = form.title.data.strip()
        post.body = form.body.data
        post.is_private = form.is_private.data
        post.category_id = form.category_id.data
        post.tags = parse_tags(form.tags_text.data)
        db.session.commit()
        flash("Запись обновлена", "success")
        return redirect(url_for("post_view", post_id=post.id))
    if request.method == "GET":
        form.title.data = post.title
        form.body.data = post.body
        form.is_private.data = post.is_private
        form.category_id.data = post.category_id
        form.tags_text.data = ", ".join(t.name for t in post.tags)
    return render_template("post_form.html", form=form, heading="Редактирование записи")


@app.route("/post/<int:post_id>/delete", methods=["POST"])
@login_required
def post_delete(post_id):
    post = db.get_or_404(Post, post_id)
    if not can_edit(post):
        abort(403)
    db.session.delete(post)
    db.session.commit()
    flash("Запись удалена", "success")
    return redirect(url_for("index"))


# ---------- категории и теги (CRUD) ----------

def names_list(model, kind, title):
    form = NameForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        if find_by_name(model, name):
            flash(f"«{name}» уже существует", "error")
        else:
            db.session.add(model(name=name))
            db.session.commit()
            flash(f"«{name}» добавлено", "success")
        return redirect(url_for(kind + "_list"))
    items = db.session.scalars(db.select(model).order_by(model.name)).all()
    return render_template("names.html", form=form, items=items, kind=kind, title=title, editing=None)


def names_edit(model, kind, title, item_id):
    item = db.get_or_404(model, item_id)
    form = NameForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        other = find_by_name(model, name)
        if other and other.id != item.id:
            flash(f"«{name}» уже существует", "error")
        else:
            item.name = name
            db.session.commit()
            flash("Название изменено", "success")
            return redirect(url_for(kind + "_list"))
    if request.method == "GET":
        form.name.data = item.name
    items = db.session.scalars(db.select(model).order_by(model.name)).all()
    return render_template("names.html", form=form, items=items, kind=kind, title=title, editing=item)


@app.route("/categories", methods=["GET", "POST"])
@login_required
def category_list():
    return names_list(Category, "category", "Категории")


@app.route("/categories/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def category_edit(item_id):
    return names_edit(Category, "category", "Категории", item_id)


@app.route("/categories/<int:item_id>/delete", methods=["POST"])
@login_required
def category_delete(item_id):
    cat = db.get_or_404(Category, item_id)
    if cat.posts:
        flash(f"Нельзя удалить «{cat.name}»: в категории есть записи ({len(cat.posts)})", "error")
    else:
        db.session.delete(cat)
        db.session.commit()
        flash("Категория удалена", "success")
    return redirect(url_for("category_list"))


@app.route("/tags", methods=["GET", "POST"])
@login_required
def tag_list():
    return names_list(Tag, "tag", "Теги")


@app.route("/tags/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def tag_edit(item_id):
    return names_edit(Tag, "tag", "Теги", item_id)


@app.route("/tags/<int:item_id>/delete", methods=["POST"])
@login_required
def tag_delete(item_id):
    tag = db.get_or_404(Tag, item_id)
    db.session.delete(tag)  # связи с постами удаляются автоматически
    db.session.commit()
    flash("Тег удалён", "success")
    return redirect(url_for("tag_list"))


with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run(debug=True)