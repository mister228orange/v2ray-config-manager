import functools
import json
import subprocess
import time
import uuid
from typing import Callable, Any
import  logging

from db import get_clients, Client, Sesstart

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


SERVER_CONFIG_TEMPLATE = {
    "log": {
        "loglevel": "warning",
        "access": "/var/log/v2ray/access.log",
        "error": "/var/log/v2ray/error.log"
    },
    "inbounds": [
        {
            "port": 10086,
            "protocol": "vmess",
            "settings": {
                "clients": None
            }
        }
    ],
    "outbounds": [
        {
            "protocol": "freedom"
        }
    ]
}

CONFIG_PATH =  "config.json"

def restart_v2ray_after(func: Callable) -> Callable:
    """
    Декоратор для перезапуска V2Ray после выполнения функции.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        try:
            # Выполняем исходную функцию
            result = func(*args, **kwargs)

            # Перезапускаем V2Ray после успешного выполнения
            logger.info("Перезапускаем V2Ray после выполнения функции")
            restart_v2ray()

            return result
        except Exception as e:
            logger.error(f"Ошибка при выполнении функции {func.__name__}: {e}")
            raise

    return wrapper


def restart_v2ray():
    config = SERVER_CONFIG_TEMPLATE
    with Sesstart() as db_s, open(CONFIG_PATH, 'w') as f:
        config['inbounds'][0]['settings']['clients'] = [client.to_dict() for client in get_clients(db_s)]
        json.dump(config, f, indent=2)
    try:
        # Способ 1: Отправка сигнала HUP процессу V2Ray
        logger.info("Пытаемся перезапустить V2Ray через сигнал HUP...")
        subprocess.run(['pkill', '-HUP', 'v2ray'], check=True)
        logger.info("V2Ray успешно перезапущен через сигнал HUP")
        return
    except Exception as e:
        logger.warning("Не удалось перезапустить V2Ray через сигнал HUP, пробуем другой способ...", e)

    try:
        # Способ 2: Использование systemctl (если V2Ray работает как сервис)
        logger.info("Пытаемся перезапустить V2Ray через systemctl...")
        subprocess.run(['systemctl', 'restart', 'v2ray'], check=True)
        logger.info("V2Ray успешно перезапущен через systemctl")
        return
    except (subprocess.CalledProcessError, FileNotFoundError):
        logger.warning("Не удалось перезапустить V2Ray через systemctl, пробуем другой способ...")

    try:
        # Способ 3: Прямой запуск бинарника с конфигом
        logger.info("Пытаемся перезапустить V2Ray напрямую...")
        subprocess.run(['pkill', 'v2ray'], check=False)  # Сначала убиваем процесс
        subprocess.Popen(['/usr/bin/v2ray', '-config', '/etc/v2ray/config.json'])  # Запускаем снова
        logger.info("V2Ray успешно перезапущен напрямую")
        return
    except Exception as e:
        logger.error(f"Не удалось перезапустить V2Ray: {e}")
        raise Exception("Не удалось перезапустить V2Ray после изменения конфигурации")


@restart_v2ray_after
def create_client(session, tg_id: str, expired_date: int) -> Client:

    client = Client(
        uuid=str(uuid.uuid4()),
        tg_id=tg_id,
        expired_date=expired_date,
        created_at=int(time.time())
    )

    session.add(client)
    session.commit()
    return client

@restart_v2ray_after
def remove_expired_clients(session) -> None:
    """Pretend this function deletes expired tokens from the database"""
    ex = [client for client in get_clients(session) if client.is_expired()]
    for c in ex:
        session.delete(c)
    session.commit()
