import json
import os
from datetime import datetime

from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_FILE = os.path.join(DATA_DIR, "users.json")  # единственный файл с данными

# Начальная учётная запись администратора (создаётся при первом запуске)
DEFAULT_ADMIN = "admin"
DEFAULT_ADMIN_PASSWORD = "Admin#2026pass"


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def load_users():
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_users(users):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=4)


def find_username(username):
    """Поиск без учёта регистра. Возвращает ключ или None."""
    for key in load_users():
        if key.lower() == username.lower():
            return key
    return None


def init_db():
    """Создаёт администратора, если файла данных ещё нет."""
    if not os.path.exists(DB_FILE):
        save_users(
            {
                DEFAULT_ADMIN: {
                    "password_hash": generate_password_hash(DEFAULT_ADMIN_PASSWORD),
                    "registered_at": now(),
                    "last_login": None,
                    "created_by": None,
                }
            }
        )