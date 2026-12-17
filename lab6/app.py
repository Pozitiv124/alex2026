import hashlib
import json
import mimetypes
import os
import uuid
from datetime import datetime

from flask import Flask, flash, redirect, render_template, request, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "upload")
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_FILE = os.path.join(DATA_DIR, "files.json")

# Запрещённые расширения
FORBIDDEN_EXTENSIONS = {
    ".exe", ".sh", ".php", ".js", ".bat", ".cmd", ".com", ".msi",
    ".dll", ".vbs", ".py", ".pl", ".jar", ".scr",
}
# Запрещённые MIME-типы (проверка через mimetypes)
FORBIDDEN_MIME_TYPES = {
    "application/x-msdownload",
    "application/x-sh",
    "application/x-shellscript",
    "application/x-php",
    "application/javascript",
    "text/javascript",
    "application/x-msdos-program",
    "application/x-dosexec",
}

app = Flask(__name__)
app.config["SECRET_KEY"] = "lab6-secret-key"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 МБ

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)


def load_db():
    """Читает информацию о загруженных файлах из JSON."""
    if not os.path.exists(DB_FILE):
        return []
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def save_db(records):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=4)


def calc_md5(file_storage):
    """Считает MD5 потока, не загружая файл целиком в память."""
    md5 = hashlib.md5()
    for chunk in iter(lambda: file_storage.stream.read(8192), b""):
        md5.update(chunk)
    file_storage.stream.seek(0)
    return md5.hexdigest()


def is_forbidden(filename):
    """Проверка расширения и MIME-типа. Возвращает причину или None."""
    ext = os.path.splitext(filename)[1].lower()
    if ext in FORBIDDEN_EXTENSIONS:
        return f"расширение «{ext}» запрещено"
    mime, _ = mimetypes.guess_type(filename)
    if mime in FORBIDDEN_MIME_TYPES:
        return f"тип файла «{mime}» запрещён"
    return None


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files.get("file")

        if file is None or file.filename == "":
            flash("Ошибка: файл не выбран", "error")
            return redirect(url_for("index"))

        original_name = file.filename

        reason = is_forbidden(original_name)
        if reason:
            flash(f"Ошибка: файл «{original_name}» не загружен — {reason}", "error")
            return redirect(url_for("index"))

        md5_hash = calc_md5(file)
        records = load_db()
        for rec in records:
            if rec["md5"] == md5_hash:
                flash(
                    f"Ошибка: файл «{original_name}» не загружен — дубликат "
                    f"файла «{rec['original_name']}»",
                    "error",
                )
                return redirect(url_for("index"))

        ext = os.path.splitext(original_name)[1].lower()
        file_uuid = uuid.uuid4().hex
        # Пример: upload/99/6d/996d8d97...jpg
        sub_dir = os.path.join(file_uuid[:2], file_uuid[2:4])
        os.makedirs(os.path.join(UPLOAD_DIR, sub_dir), exist_ok=True)
        stored_name = file_uuid + ext
        rel_path = "/".join(["upload", file_uuid[:2], file_uuid[2:4], stored_name])
        file.save(os.path.join(BASE_DIR, *rel_path.split("/")))

        records.append(
            {
                "uuid_name": stored_name,
                "original_name": original_name,
                "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "path": "/" + rel_path,
                "extension": ext,
                "md5": md5_hash,
            }
        )
        save_db(records)
        flash(f"Файл «{original_name}» успешно загружен", "success")
        return redirect(url_for("index"))

    return render_template("index.html", files=load_db())


@app.errorhandler(413)
def too_large(_):
    flash("Ошибка: файл слишком большой (максимум 16 МБ)", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)