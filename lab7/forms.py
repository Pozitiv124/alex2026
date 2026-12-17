import re

from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, EqualTo, Length, Regexp, ValidationError

import storage

COMMON_PASSWORDS = {
    "password", "password1", "12345678", "123456789", "qwerty123",
    "qwertyui", "11111111", "iloveyou", "admin123", "letmein1",
}


class LoginForm(FlaskForm):
    username = StringField("Имя пользователя", validators=[DataRequired("Введите имя пользователя")])
    password = PasswordField("Пароль", validators=[DataRequired("Введите пароль")])
    submit = SubmitField("Войти")


class RegisterForm(FlaskForm):
    username = StringField(
        "Имя пользователя",
        validators=[
            DataRequired("Введите имя пользователя"),
            Length(min=3, max=20, message="Длина имени — от 3 до 20 символов"),
            Regexp(
                r"^[A-Za-z0-9_]+$",
                message="Имя может содержать только латинские буквы, цифры и «_»",
            ),
        ],
    )
    password = PasswordField("Пароль", validators=[DataRequired("Введите пароль")])
    confirm = PasswordField(
        "Повторите пароль",
        validators=[DataRequired("Повторите пароль"), EqualTo("password", message="Пароли не совпадают")],
    )
    submit = SubmitField("Создать пользователя")

    def validate_username(self, field):
        if storage.find_username(field.data):
            raise ValidationError("Пользователь с таким именем уже существует")

    def validate_password(self, field):
        pwd = field.data
        if len(pwd) < 8:
            raise ValidationError("Пароль слишком короткий: минимум 8 символов")
        if not re.search(r"[a-z]", pwd):
            raise ValidationError("Пароль должен содержать строчную букву")
        if not re.search(r"[A-Z]", pwd):
            raise ValidationError("Пароль должен содержать заглавную букву")
        if not re.search(r"\d", pwd):
            raise ValidationError("Пароль должен содержать цифру")
        if not re.search(r"[^\w\s]|_", pwd):
            raise ValidationError("Пароль должен содержать специальный символ (например, !, #, $)")
        if pwd.lower() in COMMON_PASSWORDS:
            raise ValidationError("Слишком простой пароль")
        username = (self.username.data or "").lower()
        if username and username in pwd.lower():
            raise ValidationError("Пароль не должен содержать имя пользователя")