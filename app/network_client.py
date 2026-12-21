import threading
import requests
import socketio
from loguru import logger
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QPixmap
import base64


class ServerBridge(QObject):
    """
    Изолированный клиент для общения с сервером OrbitSystem.
    Держит постоянную WebSocket-сессию (Socket.IO) и выполняет REST-запросы в фоновых потоках.
    """
    # Сигналы для безопасной передачи событий в главный поток UI
    connection_changed = pyqtSignal(bool, str)      # (is_connected, status_message)
    access_granted = pyqtSignal(dict)               # Данные прошедшего пользователя
    access_denied = pyqtSignal(dict)                # Данные об отказе / неизвестном лице
    turnstile_updated = pyqtSignal(dict)            # Телеметрия турникета (OPENED, CLOSED, LOCKED, ALARM)
    command_result = pyqtSignal(bool, str)          # Результат ручной команды охранника

    def __init__(self, server_url: str, api_token: str, turnstile_id: str | int):
        super().__init__()
        self.server_url = server_url.rstrip("/")
        self.headers = {"API-KEY": api_token}
        self.turnstile_id = turnstile_id
        self._running = False

        self.sio = socketio.Client(
            reconnection=True,
            reconnection_attempts=0,       # Бесконечные попытки реконнекта
            reconnection_delay=1,          # Начальная задержка 1 сек
            reconnection_delay_max=10,     # Максимальная задержка 10 сек
            logger=False,
            engineio_logger=False
        )
        self._register_socket_events()

    def _register_socket_events(self):
        """Регистрация обработчиков входящих Push-событий от сервера."""

        @self.sio.event
        def connect():
            logger.success(f"WebSocket подключен к {self.server_url}")
            self.connection_changed.emit(True, "СЕРВЕР: ОНЛАЙН")
            # МЕНЯЕМ ИМЯ СОБЫТИЯ НА НОВОЕ
            self.sio.emit("join-client", self.turnstile_id)

        @self.sio.event
        def disconnect():
            logger.warning("WebSocket отключен от сервера. Попытка переподключения...")
            self.connection_changed.emit(False, "СЕРВЕР: ПЕРЕПОДКЛЮЧЕНИЕ...")

        @self.sio.event
        def connect_error(data):
            logger.error(f"Ошибка подключения WebSocket: {data}")
            self.connection_changed.emit(False, "СЕРВЕР: НЕТ СВЯЗИ")

        @self.sio.on("access_granted")
        def on_access_granted(data: dict):
            logger.info(f"Событие прохода: {data.get('name')}")
            self.access_granted.emit(data)
            
        @self.sio.on("access_denied")
        def on_access_denied_ui(data: dict):
            logger.warning(f"Отказ в доступе: {data}")
            self.access_denied.emit(data)
        @self.sio.on("turnstile_status")
        def on_turnstile_status_update(data: dict):
            logger.debug(f"Статус турникета обновлен: {data}")
            self.turnstile_updated.emit(data)
            
    def start(self):
        """Запуск Socket.IO клиента в фоновом демоне."""
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._connect_loop, daemon=True).start()

    def _connect_loop(self):
        while self._running:
            try:
                if not self.sio.connected:
                    self.sio.connect(
                        self.server_url,
                        headers=self.headers,
                        transports=["websocket"]
                    )
                    self.sio.wait()
            except Exception as e:
                logger.debug(f"Ожидание доступности сервера ({e})...")
                self.connection_changed.emit(False, "СЕРВЕР: ОФЛАЙН")
                self.sio.sleep(3)

    def stop(self):
        """Корректное закрытие сессии при выходе из приложения."""
        self._running = False
        if self.sio.connected:
            self.sio.disconnect()

    # --- АСИНХРОННЫЕ REST-КОМАНДЫ УПРАВЛЕНИЯ ---

    def send_turnstile_command(self, action: str):
        """
        Отправляет команду управления турникетом в отдельном потоке (не блокирует UI).
        Доступные action: 'open_once', 'lock', 'unlock', 'free_pass', 'reset_alarm'
        """
        threading.Thread(
            target=self._post_command,
            args=(action,),
            daemon=True
        ).start()

    def _post_command(self, action: str):
        url = f"{self.server_url}/api/v1/security-client/turnslite"
        payload = {
            "turn_id": self.turnstile_id,
            "action": action
        }
        try:
            resp = requests.post(url, json=payload, headers=self.headers, timeout=3)
            if resp.status_code == 200:
                logger.success(f"Команда '{action}' выполнена сервером.")
                self.command_result.emit(True, f"Команда выполнена: {action}")
            else:
                msg = f"Ошибка сервера ({resp.status_code})"
                logger.error(msg)
                self.command_result.emit(False, msg)
        except requests.RequestException as e:
            msg = "Нет связи с сервером для отправки команды"
            logger.error(f"{msg}: {e}")
            self.command_result.emit(False, msg)