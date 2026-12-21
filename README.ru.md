<div align="center">

<!-- Переключатель языка -->
<p align="right">
  <a href="README.md">English</a> | <strong>Русский</strong>
</p>

<img src="docs/assets/banner.png" alt="Баннер системы Orbyte" width="100%" />

# 🖥️ ORBYTE GUARD WORKSTATION

### Десктопное кросс-платформенное приложение для поста охраны в составе Orbyte System 


[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/UI-PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://www.riverbankcomputing.com/software/pyqt/)
[![Socket.IO](https://img.shields.io/badge/Realtime-Socket.IO-010101?style=for-the-badge&logo=socketdotio&logoColor=white)](https://socket.io/)
[![OpenCV](https://img.shields.io/badge/Video-OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)

[Преимущества](#-почему-orbyte-guard-workstation) • [Архитектура](#-архитектура-клиента) • [Интерфейс оператора](#-рабочее-место-и-сценарии) • [Быстрый старт](#-быстрый-старт) • [Экосистема](#-экосистема-orbyte) • [Лицензия](#-лицензия)

</div>

---

> **Orbyte Guard Workstation** — десктопное АРМ сотрудника охраны или оператора проходной в составе проекта **Orbyte System**. объединяет видеопоток с камеры проходной, упрвление турникетом через интерфейс, сравнительный контроль "фото в базе данных | Фото с камеры", поток событий, телеметрию.

<div align="center">
  <img src="docs/assets/guard-app.png" width="90%" />
  <br />
  <sub><em>Обзор интерфейса: видеопоток, карточка сверки «Фото в БД / Кадр с камеры» ниже поток событий, сверху телеметрия, снизу панель управления турникетом.</em></sub>
</div>


## 🎛️ Рабочее место и сценарии

Интерфейс разделён в пропорции **65% / 35%** для оптимального восприятия на широкоформатных мониторах КПП:

| Зона экрана |  | Назначение |
| :--- | :--- | :--- |
| **Верхняя панель телеметрии** |  | Телеметрия состояний сервер, шлюза, турникета. |
| **Видео-окно (Слева)** |  | Видео-поток с камеры. |
| **Пульт управления (Снизу слева)** |  | Прямое ручное управление физическим турникетом. |
| **Карточка верификации (Справа сверху)** |  | Сравнение фото из БД и кадра с камеры, процент уверенности и заметки по человеку. |
| **Лента событий (Справа снизу)** |  | Цветовая история последних 15 разрешённых и отклонённых проходов с метками времени. |
---

## 📁 Структура репозитория

```text
repository/
└── app/
    ├── main.py               # Точка входа PyQt6, тёмная QSS-тема и настройка Loguru
    ├── ui_client.py          # Пользовательский интерфейс
    ├── network_client.py     # Websocket клиент
    ├── video_worker.py       # захват кадров с камеры
    └── config_manager.py     # Конфигурация приложения через Pydantic Settings (.env)
```

---

## 🏗 Архитектура клиента

Приложение строго разделяет **захват видео**, **сетевой обмен** и **отрисовку интерфейса** по независимым потокам через механизм Qt Signals & Slots — интерфейс остаётся плавным даже при обрыве связи с камерой или сервером.

```mermaid
flowchart LR
    subgraph Sources ["Other source"]
        CAM["USB / V4L2 / RTSP Cameras"]
        SRV["Orbyte Core Server (Flask + Socket.IO)"]
    end

    subgraph Desktop ["Orbyte Guard Workstation (main.py)"]
        ENV[".env"]
        CF["config_manager.py"]
        VW["video_worker.py"]
        NC["network_client.py"]
        UI["ui_client.py"]
    end
    CF --> ENV
    VW --> CF
    NC --> CF
    VW --> |"Request frame"| CAM
    CAM --> |Response frame| VW
    VW --> |"Paste frame in UI"| UI
    UI --> |"Send commands"| NC
    NC --> |"Update UI\n(pyqtSignal)"| UI
    SRV <--> |"Websocket session"| NC
```


## 🚀 Быстрый старт

### 1. Требования
* **Python 3.10+**
* Запущенный сервер **[Orbyte Server]** (основной сервер на порту `5000`).
* Подключённая USB-камера или сетевая IP-камера с **RTSP**.

### 2. Клонирование и установка зависимостей

```bash
git clone https://github.com/<your-org>/pacs-orbyte-desktop-app.git
cd pacs-orbyte-desktop-app

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install PyQt6 opencv-python python-socketio[client] requests pydantic-settings loguru
```

### 3. Настройка переменных окружения

Создайте файл `.env` в рабочей директории запуска приложения (обычно корень проекта или `app/`), указав параметры подключения к **Orbyte Server**, идентификатор турникета и источник видеопотока.

В `app/config_manager.py` используется `pydantic_settings` с префиксом **`APP_`**, поэтому все переменные окружения в `.env` должны указываться с префиксом `APP_` (регистр в `.env` / окружении может быть верхним или нижним, Pydantic сопоставляет их без учёта регистра).

| Переменная в `.env` | Поле в `Settings` | По умолчанию | Описание |
| :--- | :--- | :--- | :--- |
| `APP_SERVER_PROTO` | `server_proto` | `http` | Протокол подключения к Orbyte Server (`http` или `https`) |
| `APP_SERVER_ADDR` | `server_addr` | `127.0.0.1` | IP-адрес или хост Orbyte Server |
| `APP_SERVER_PORT` | `server_port` | `5000` | Порт главного сервера Orbyte |
| `APP_AUTH_TOKEN` | `auth_token` | `API_KEY` | Секретный токен (`API-KEY`) для авторизации клиента на сервере |
| `APP_API_SECURITY` | `api_security` | `/api/v1/security/` | Базовый путь к API-эндпоинтам управления охраной |
| `APP_TURN_ID` | `turn_id` | `1` | Идентификатор турникета (`turnstile_id` / `turn_id`) для WebSocket-комнаты и команд |
| `APP_BASE_DIRECTORY` | `base_directory` | `.` | Базовая рабочая директория приложения |
| `APP_DATA_PATH` | `data_path` | `/data` | Путь для сохранения данных приложения |
| `APP_LOGS_PATH` | `logs_path` | `application.log` | Путь к файлу логов `loguru` |
| `APP_LOGS_SIZE` | `logs_size` | `100 mb` | Максимальный размер файла лога до ротации |
| `APP_LOGS_COMPRESSION` | `logs_compression` | `zip` | Формат сжатия ротируемых логов |
| `APP_VIDEO_SOURCE` | `video_source` | `0` | Источник видео: индекс камеры (0) или RTSP-ссылка |
| `APP_VIDEO_WEB_ADDR_PORT` | `video_web_addr_port` | `http://camera-addr:camera-port` | Не актульно(в текущей реализации напрямую не используется) |

Пример содержимого `.env`:

```env
APP_SERVER_PROTO=http
APP_SERVER_ADDR=127.0.0.1
APP_SERVER_PORT=5000
APP_AUTH_TOKEN=your_secret_api_key
APP_API_SECURITY=/api/v1/security/
APP_TURN_ID=1
APP_BASE_DIRECTORY=.
APP_DATA_PATH=/data
APP_LOGS_PATH=application.log
APP_LOGS_SIZE=100 mb
APP_LOGS_COMPRESSION=zip
APP_VIDEO_SOURCE=0
#APP_VIDEO_WEB_ADDR_PORT=[http://192.168.0.72:4444](http://192.168.0.72:4444)
```
### 4. Запуск



```bash
python app/main.py
```

После запуска приложение автоматически подключится к серверу, поднимет видеопоток с камеры и начнёт отображать телеметрию проходной в реальном времени.

---

## Части проекта

| Компонент | Стек | Назначение | Репозиторий |
| :--- | :--- | :--- | :--- |
| **Orbyte System** | — | Главный обзорный репозиторий и общая документация | [`orbyte-project`](https://github.com/BOD1KK/orbyte-project) |
| **Orbyte Server** | Python, FastAPI, Flask, SQLite, ONNX, OpenCV | Центральный сервер, CV-сервис, API, веб-портал, аналитика и оркестрация устройств | [`orbyte-server`](https://github.com/BOD1KK/orbyte-server) |
| **Orbyte Gateway** | Bare-metal STM32, C/C++, UDP/IP, RS-485 | Прозрачный шлюз связи `RAW UDP/IP ↔ RAW RS-485` с телеметрией | [`orbyte-gateway`](https://github.com/BOD1KK/orbyte-gateway) |
| **Orbyte Turnstile** | RTOS ESP32-C6, C/C++, RS-485 | Прошивка демо-стенда турникета (со встроенным RFID-считывателем) | [`orbyte-turnstile`](https://github.com/BOD1KK/orbyte-turnslite) |
| **Orbyte Client** *(текущий)* | Python, PyQt6, REST, WebSocket | Кроссплатформенное АРМ* поста охраны | [`orbyte-client`](https://github.com/BOD1KK/orbyte-client) |

*\* АРМ — автоматизированное рабочее место.*

---

## 📜 Лицензия

Исходный код **Orbyte Guard Workstation** распространяется под лицензией **[MIT License](LICENSE)** — его можно свободно использовать, изучать, модифицировать и внедрять.

> **Примечание по GUI-фреймворку:** Приложение использует библиотеку **PyQt6**, распространяемую Riverbank Computing под лицензией **GNU GPL v3** (либо коммерческой лицензией PyQt). Если вы планируете распространять собранные бинарные сборки на строго пермиссивных условиях, необходимо либо соблюдать требования GPL v3 для готовой сборки, либо перевести импорты на совместимый **PySide6** (LGPL v3).

---

<div align="center">
  <sub>Создано для надёжной и открытой физической безопасности. Если проект <strong>Orbyte</strong> оказался полезным — поставьте репозиторию ⭐!</sub>
</div>
