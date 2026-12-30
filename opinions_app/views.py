from random import randrange

from .models import Opinion


def random_opinion():
    """Выбрать случайное мнение или вернуть None для пустой базы."""
    count = Opinion.query.count()
    if not count:
        return None
    return Opinion.query.order_by(Opinion.id).offset(randrange(count)).first()
