from flask_wtf import FlaskForm
from sqlalchemy import func
from wtforms import (BooleanField, PasswordField, SelectField, StringField,
                     SubmitField, TextAreaField)
from wtforms.validators import (DataRequired, EqualTo, Length, Optional,
                                Regexp, ValidationError)

from models import User, db


class LoginForm(FlaskForm):
    username = StringField("Имя пользователя", validators=[DataRequired("Введите имя пользователя")])
    password = PasswordField("Пароль", validators=[DataRequired("Введите пароль")])
    submit = SubmitField("Войти")


class RegisterForm(FlaskForm):
    username = StringField(
        "Имя пользователя",
        validators=[
            DataRequired("Введите имя пользователя"),
            Length(min=3, max=30, message="Длина имени — от 3 до 30 символов"),
            Regexp(r"^[A-Za-z0-9_]+$", message="Только латинские буквы, цифры и «_»"),
        ],
    )
    password = PasswordField(
        "Пароль",
        validators=[DataRequired("Введите пароль"), Length(min=6, message="Минимум 6 символов")],
    )
    confirm = PasswordField(
        "Повторите пароль",
        validators=[DataRequired("Повторите пароль"), EqualTo("password", message="Пароли не совпадают")],
    )
    submit = SubmitField("Зарегистрироваться")

    def validate_username(self, field):
        exists = db.session.scalar(
            db.select(User).where(func.lower(User.username) == field.data.lower())
        )
        if exists:
            raise ValidationError("Пользователь с таким именем уже существует")


class PostForm(FlaskForm):
    title = StringField(
        "Заголовок",
        validators=[DataRequired("Введите заголовок"), Length(max=200)],
    )
    body = TextAreaField("Текст", validators=[DataRequired("Введите текст записи")])
    category_id = SelectField("Категория", coerce=int)
    tags_text = StringField("Теги (через запятую)", validators=[Optional(), Length(max=200)])
    is_private = BooleanField("Приватная запись (только для авторизованных)")
    submit = SubmitField("Сохранить")


class NameForm(FlaskForm):
    name = StringField(
        "Название",
        validators=[DataRequired("Введите название"), Length(max=50, message="Максимум 50 символов")],
    )
    submit = SubmitField("Сохранить")