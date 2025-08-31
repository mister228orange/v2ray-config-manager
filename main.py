import asyncio
import functools
import json, sqlite3
import logging
import uuid
from contextlib import asynccontextmanager
from typing import Callable, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Press Shift+F10 to execute it or replace it with your code.
# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.



from db import get_clients, Sesstart, Client

session = Sesstart()

from fastapi import FastAPI, HTTPException
from sqlalchemy.orm import Session

from fastapi_utils.session import FastAPISessionMaker
from fastapi_utils.tasks import repeat_every
from v2ray_tools import remove_expired_clients, create_client

from pydantic import BaseModel

sessionmaker = FastAPISessionMaker("sqlite:///clients.db")



class ClientCreate(BaseModel):
    tg_id: str
    expired_date: int

class ClientResponse(BaseModel):
    id: int
    tg_id: str
    uuid: str
    expired_date: int
    created_at: int
    is_expired: bool




async def remove_expired_clients_task() -> None:
    while 1:
        with sessionmaker.context_session() as db:
            remove_expired_clients(db)
        await asyncio.sleep(60* 60)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Запускаем фоновую задачу
    task = asyncio.create_task(remove_expired_clients_task())

    yield

    # Отменяем задачу при завершении
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

app = FastAPI(lifespan=lifespan)



@app.post("/addclient", response_model=ClientResponse, status_code=201)
def add_client(client_data: ClientCreate):
    """Создание нового клиента"""
    with sessionmaker.context_session() as db:
        # Проверяем, существует ли уже клиент с таким tg_id
        existing_client = db.query(Client).filter(Client.tg_id == client_data.tg_id).first()
        if existing_client:
            raise HTTPException(
                status_code=400,
                detail="Клиент с таким tg_id уже существует"
            )

        # Создаем клиента
        client = create_client(db,
            client_data.tg_id,
            client_data.expired_date
        )

        return client.to_dict()


@app.get("/")
def read_root():
    """Корневой эндпоинт"""
    return {"message": "Client Management API с одним эндпоинтом /addclient"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
