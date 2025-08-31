from datetime import datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy import Integer, String, BigInteger, create_engine

DB_URL = "sqlite:///clients.db"

class Base(DeclarativeBase):
    pass


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    uuid: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    tg_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    expired_date: Mapped[int] = mapped_column(BigInteger, nullable=False)  # Unix timestamp

    # Дополнительные поля для удобства
    created_at: Mapped[int] = mapped_column(BigInteger, default=lambda: int(datetime.now().timestamp()))

    def __repr__(self):
        return f"<Client(id={self.id}, tg_id={self.tg_id}, expired_date={self.expired_date})> uuid={self.uuid}"

    def to_dict(self):
        return  {"id": self.uuid}

    def is_expired(self) -> bool:
        """Проверяет, истек ли срок действия клиента"""
        return datetime.now().timestamp() > self.expired_date


def is_expired(client: Client) -> bool:
    """Проверяет, истек ли срок действия клиента"""
    return datetime.now().timestamp() > client.expired_date

def get_clients(session) -> list[Client]:
    """Возвращает список активных (не истекших) клиентов"""

    return session.query(Client).all()



engine = create_engine(
    "sqlite:///clients.db", connect_args={"autocommit": False}
)
Base.metadata.create_all(engine)
Sesstart = sessionmaker(engine)
# with Sesstart() as session:
#     # c1 = create_client(session, 'id1', int(time.time()))
#     # c2 = create_client(session, 'id2', int(time.time()) + 1000)
#     # c3 = create_client(session, 'id3', int(time.time()) + 100000)
#     ex = [client for client in get_clients(session) if client.is_expired()]
#     for c in ex:
#         session.delete(c)
#         session.commit()
#     print(get_clients(session))