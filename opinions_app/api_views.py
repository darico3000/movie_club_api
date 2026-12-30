from http import HTTPStatus

from flask import abort, jsonify, request
from sqlalchemy.exc import IntegrityError

from . import app, db
from .models import Opinion
from .views import random_opinion


def find_opinion(id):
    """Получить мнение по идентификатору или прервать запрос."""
    opinion = db.session.get(Opinion, id)
    if opinion is None:
        abort(app.make_response((jsonify(error='Мнение не найдено'), 404)))
    return opinion


def validate_fields(data, creating):
    """Вернуть описание первой ошибки в переданных полях."""
    if not isinstance(data, dict):
        if not creating:
            return 'Ожидается объект JSON'
        data = {}
    for field in ('title', 'text'):
        if creating or field in data:
            value = data.get(field)
            if not isinstance(value, str) or not value.strip():
                return 'Поля title и text обязательны'
    for field in ('title', 'source', 'added_by'):
        value = data.get(field)
        limit = getattr(Opinion, field).type.length
        if value is not None and (
            not isinstance(value, str) or len(value) > limit
        ):
            return f'Некорректное поле {field}'
    return None


def save_opinion(opinion, *, creating=False):
    """Проверить поля и сохранить изменения одной транзакцией."""
    data = request.get_json(silent=True)
    error = validate_fields(data, creating)
    if error:
        return jsonify(error=error), HTTPStatus.BAD_REQUEST
    opinion.from_dict(data)
    if creating:
        db.session.add(opinion)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error='Мнение уже существует'), HTTPStatus.CONFLICT
    status = HTTPStatus.CREATED if creating else HTTPStatus.OK
    return jsonify(opinion=opinion.to_dict()), status


@app.get('/api/opinions/')
def get_opinions():
    """Вернуть мнения с возможностью поиска по части названия."""
    title = request.args.get('title', '')
    query = Opinion.query.order_by(Opinion.id)
    if title and db.engine.name == 'sqlite' and not title.isascii():
        # Встроенный lower в SQLite меняет регистр только для ASCII.
        needle = title.casefold()
        query = (item for item in query if needle in item.title.casefold())
    elif title:
        query = query.filter(Opinion.title.icontains(title, autoescape=True))
    return jsonify(opinions=[item.to_dict() for item in query])


@app.post('/api/opinions/')
def add_opinion():
    """Добавить мнение."""
    return save_opinion(Opinion(), creating=True)


@app.get('/api/opinions/<int:id>/')
def get_opinion(id):
    """Вернуть одно мнение."""
    return jsonify(opinion=find_opinion(id).to_dict())


@app.patch('/api/opinions/<int:id>/')
def update_opinion(id):
    """Частично обновить мнение."""
    return save_opinion(find_opinion(id))


@app.delete('/api/opinions/<int:id>/')
def delete_opinion(id):
    """Удалить мнение."""
    db.session.delete(find_opinion(id))
    db.session.commit()
    return '', HTTPStatus.NO_CONTENT


@app.get('/api/opinions/random/')
def get_random_opinion():
    """Вернуть случайное мнение из базы."""
    opinion = random_opinion()
    if opinion is None:
        return jsonify(error='В базе нет мнений'), HTTPStatus.NOT_FOUND
    return jsonify(opinion=opinion.to_dict())
