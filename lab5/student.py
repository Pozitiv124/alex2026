from flask import Flask, request, jsonify
from datetime import datetime, timezone, timedelta

app = Flask(__name__)

tasks = []
next_id = 1

MAX_TITLE_LEN = 200
DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 100


def now_iso():
    """Текущее время в ISO 8601 UTC."""
<<<<<<< HEAD
    return datetime.now(timezone.utc).isoformat()


=======
    # TODO: вернуть datetime.now(timezone.utc).isoformat()
    raise NotImplementedError
    
>>>>>>> e2fd22f4dbca663ff27a9681af8a5fd1447bbf9a
def normalize(title):
    """Нормализация title для сравнения: убрать пробелы и перевести в нижний регистр."""
    return " ".join(title.split()).lower()


def err(message, code):
    """JSON-ответ об ошибке: {"error": message} с заданным кодом."""
    return jsonify({"error": message}), code


def find_task(task_id):
    """Найти задачу по id или вернуть None."""
    for t in tasks:
        if t["id"] == task_id:
            return t
    return None


def title_exists(title, exclude_id=None):
    """Есть ли уже задача с таким title (с нормализацией)?

    exclude_id — id задачи, которую переименовываем (её собственное название
    дубликатом не считается).
    """
    return any(
        t["id"] != exclude_id and normalize(t["title"]) == normalize(title)
        for t in tasks
    )


def validate_title(data, exclude_id=None):
    """Валидация title. Возвращает (title, None) или (None, error_response).

    Правила:
      - отсутствует           -> 400
      - не строка / пустая    -> 422
      - длиннее MAX_TITLE_LEN -> 422
      - дубликат              -> 409
    """
    if "title" not in data:
        return None, err("поле title обязательно", 400)
    title = data["title"]
    if not isinstance(title, str) or not title.strip():
        return None, err("title должен быть непустой строкой", 422)
    title = title.strip()
    if len(title) > MAX_TITLE_LEN:
        return None, err("title длиннее 200 символов", 422)
    if title_exists(title, exclude_id):
        return None, err("задача с таким названием уже существует", 409)
    return title, None


def seed():
    """Заполнить хранилище демонстрационными задачами при старте."""
    global next_id
    items = [
        ("Купить молоко", True),
        ("Выучить REST", False),
        ("Сдать лабораторную", True),
        ("Проверить почту", False),
        ("Позвонить маме", False),
    ]
    now = datetime.now(timezone.utc)
    for i, (title, done) in enumerate(items):
        tasks.append({
            "id": i + 1,
            "title": title,
            "done": done,
            "created_at": (now - timedelta(hours=5) + timedelta(hours=i)).isoformat(),
        })
    next_id = len(items) + 1


# Вызов seed() при импорте модуля
<<<<<<< HEAD
seed()
=======
# seed()
>>>>>>> e2fd22f4dbca663ff27a9681af8a5fd1447bbf9a

@app.get("/tasks")
def list_tasks():
    """GET /tasks — список с фильтрами, сортировкой и пагинацией.

    Query: done, q, sort, order, page, per_page.
    Ответ: {items, page, per_page, total, pages}.
    """
    done = request.args.get("done")
    if done not in (None, "true", "false"):
        return err("done должен быть true или false", 400)

    sort = request.args.get("sort", "created_at")
    if sort not in ("id", "title", "created_at"):
        return err("sort должен быть id, title или created_at", 400)

    order = request.args.get("order", "asc")
    if order not in ("asc", "desc"):
        return err("order должен быть asc или desc", 400)

    try:
        page = int(request.args.get("page", 1))
    except ValueError:
        return err("page должен быть целым числом >= 1", 400)
    if page < 1:
        return err("page должен быть целым числом >= 1", 400)

    try:
        per_page = int(request.args.get("per_page", DEFAULT_PER_PAGE))
    except ValueError:
        return err("per_page должен быть целым числом от 1 до 100", 400)
    if per_page < 1 or per_page > MAX_PER_PAGE:
        return err("per_page должен быть целым числом от 1 до 100", 400)

    result = tasks
    if done is not None:
        result = [t for t in result if t["done"] == (done == "true")]
    q = request.args.get("q")
    if q is not None:
        result = [t for t in result if normalize(q) in normalize(t["title"])]

    result = sorted(result, key=lambda t: t[sort], reverse=(order == "desc"))

    total = len(result)
    pages = max(1, (total + per_page - 1) // per_page)
    start = (page - 1) * per_page

    return jsonify({
        "items": result[start:start + per_page],
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
    }), 200


@app.get("/tasks/<int:task_id>")
def get_task(task_id):
    """GET /tasks/<id> — одна задача. 404, если нет."""
    task = find_task(task_id)
    if task is None:
        return err("задача не найдена", 404)
    return jsonify(task), 200


@app.post("/tasks")
def create_task():
    """POST /tasks — создать задачу.

    Тело — JSON-объект {title, done?}.
    Валидация title через validate_title().
    Ответ 201 с созданной задачей.
    """
    global next_id
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("тело запроса должно быть JSON-объектом", 400)

    title, error = validate_title(data)
    if error:
        return error

    task = {
        "id": next_id,
        "title": title,
        "done": bool(data.get("done", False)),
        "created_at": now_iso(),
    }
    tasks.append(task)
    next_id += 1
    return jsonify(task), 201


@app.put("/tasks/<int:task_id>")
def replace_task(task_id):
    """PUT /tasks/<id> — полная замена ресурса.

    Как POST, но: 404 если нет задачи; validate_title(..., exclude_id=task_id);
    отсутствующий done -> False.
    """
    task = find_task(task_id)
    if task is None:
        return err("задача не найдена", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("тело запроса должно быть JSON-объектом", 400)

    title, error = validate_title(data, exclude_id=task_id)
    if error:
        return error

    task["title"] = title
    task["done"] = bool(data.get("done", False))
    return jsonify(task), 200


@app.patch("/tasks/<int:task_id>")
def update_task(task_id):
    """PATCH /tasks/<id> — частичное обновление.

    Обновляются только переданные поля (title и/или done).
    """
    task = find_task(task_id)
    if task is None:
        return err("задача не найдена", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("тело запроса должно быть JSON-объектом", 400)

    if "title" in data:
        title, error = validate_title(data, exclude_id=task_id)
        if error:
            return error
        task["title"] = title
    if "done" in data:
        task["done"] = bool(data["done"])
    return jsonify(task), 200


@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    """DELETE /tasks/<id> — удалить задачу. 204 или 404."""
    task = find_task(task_id)
    if task is None:
        return err("задача не найдена", 404)
    tasks.remove(task)
    return "", 204


@app.get("/")
def index():
    """GET / — описание сервиса."""
    return jsonify({
        "service": "tasks-api",
        "seed": len(tasks),
        "endpoints": [
            "GET /tasks — список с фильтрами, сортировкой и пагинацией",
            "GET /tasks/<id> — одна задача",
            "POST /tasks — создание",
            "PUT /tasks/<id> — полная замена",
            "PATCH /tasks/<id> — частичное обновление",
            "DELETE /tasks/<id> — удаление",
        ],
    }), 200


if __name__ == "__main__":
    app.run(debug=True)