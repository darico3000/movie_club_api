from datetime import UTC, datetime

from . import db


class Opinion(db.Model):
    """Мнение участника киноклуба о фильме."""

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(128), nullable=False)
    text = db.Column(db.Text, nullable=False, unique=True)
    source = db.Column(db.String(256))
    timestamp = db.Column(
        db.DateTime, index=True, default=lambda: datetime.now(UTC)
    )
    added_by = db.Column(db.String(64))

    def to_dict(self):
        """Вернуть все поля мнения для ответа API."""
        return dict(
            id=self.id, title=self.title, text=self.text,
            source=self.source, timestamp=self.timestamp,
            added_by=self.added_by,
        )

    def from_dict(self, data):
        """Обновить только переданные пользователем изменяемые поля."""
        for field in ('title', 'text', 'source', 'added_by'):
            if field in data:
                setattr(self, field, data[field])
