
<div align="center">

<!-- Language switcher -->
<p align="right">
  <strong>English</strong> | <a href="README.ru.md">Русский</a>
</p>

<img src="docs/assets/banner.png" alt="Orbyte System Banner" width="100%" />

# 🖥️ ORBYTE GUARD WORKSTATION

### Cross-platform desktop security guard workstation as part of Orbyte System

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=for-the-badge)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PyQt6](https://img.shields.io/badge/UI-PyQt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://www.riverbankcomputing.com/software/pyqt/)
[![Socket.IO](https://img.shields.io/badge/Realtime-Socket.IO-010101?style=for-the-badge&logo=socketdotio&logoColor=white)](https://socket.io/)
[![OpenCV](https://img.shields.io/badge/Video-OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)

[Features](#-workspace-and-scenarios) • [Architecture](#-client-architecture) • [Quick Start](#-quick-start) • [Ecosystem](#-orbyte-system-components) • [License](#-license)

</div>

---

> **Orbyte Guard Workstation** is a desktop security guard or checkpoint operator workstation for the **Orbyte System** project. It combines a checkpoint camera video feed, interactive turnstile control, comparative verification ("DB Photo | Camera Frame"), real-time event logs, and telemetry.

<div align="center">
  <img src="docs/assets/guard-app.png" width="90%" />
  <br />
  <sub><em>Interface overview: video feed, verification card («DB Photo / Camera Frame»), event feed below, telemetry on top, and turnstile control panel at the bottom.</em></div>
</div>


## 🎛️ Workspace and Scenarios

The interface is split in a **65% / 35%** ratio for optimal viewing on widescreen checkpoint monitors:

| Screen Area | Purpose |
| :--- | :--- |
| **Top Telemetry Panel** | Live state telemetry for the server, gateway, and turnstile. |
| **Video Window (Left)** | Live camera video stream. |
| **Control Panel (Bottom Left)** | Direct manual control over the physical turnstile. |
| **Verification Card (Top Right)** | Comparison of DB photo and camera frame, confidence score, and operator notes. |
| **Event Feed (Bottom Right)** | Color-coded history of the last 15 allowed and denied access attempts with timestamps. |

---

## 📁 Repository Structure

```text
repository/
└── app/
    ├── main.py               # PyQt6 entry point, dark QSS theme, and Loguru setup
    ├── ui_client.py          # User interface controllers
    ├── network_client.py     # WebSocket client
    ├── video_worker.py       # Camera frame capture worker
    └── config_manager.py     # App configuration via Pydantic Settings (.env)
```

---

## 🏗 Client Architecture

The application strictly separates **video capture**, **network exchange**, and **UI rendering** into independent threads using Qt Signals & Slots—keeping the UI fluid even during camera or server disconnects.

```mermaid
flowchart LR
    subgraph Sources ["External Sources"]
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

---

## 🚀 Quick Start

### 1. Requirements
* **Python 3.10+**
* Running **Orbyte Server** instance (main server on port `5000`).
* Connected USB camera or network IP camera via **RTSP**.

### 2. Clone and Install Dependencies

```bash
git clone [https://github.com/](https://github.com/)<your-org>/pacs-orbyte-desktop-app.git
cd pacs-orbyte-desktop-app

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install PyQt6 opencv-python python-socketio[client] requests pydantic-settings loguru
```

### 3. Environment Configuration

Create a `.env` file in the application's working directory (usually the project root or `app/`), specifying the connection parameters for the **Orbyte Server**, turnstile identifier, and video source.

`app/config_manager.py` uses `pydantic_settings` with the prefix **`APP_`**, so all environment variables in `.env` must be prefixed with `APP_` (case-insensitive in `.env` / environment).

| `.env` Variable | `Settings` Field | Default | Description |
| :--- | :--- | :--- | :--- |
| `APP_SERVER_PROTO` | `server_proto` | `http` | Orbyte Server connection protocol (`http` or `https`) |
| `APP_SERVER_ADDR` | `server_addr` | `127.0.0.1` | Orbyte Server IP address or host |
| `APP_SERVER_PORT` | `server_port` | `5000` | Orbyte main server port |
| `APP_AUTH_TOKEN` | `auth_token` | `API_KEY` | Secret token (`API-KEY`) for client authorization on the server |
| `APP_API_SECURITY` | `api_security` | `/api/v1/security/` | Base path for security management API endpoints |
| `APP_TURN_ID` | `turn_id` | `1` | Turnstile ID (`turnstile_id` / `turn_id`) for WebSocket room and commands |
| `APP_BASE_DIRECTORY` | `base_directory` | `.` | Base working directory |
| `APP_DATA_PATH` | `data_path` | `/data` | Path for saving application data |
| `APP_LOGS_PATH` | `logs_path` | `application.log` | Path to loguru log file |
| `APP_LOGS_SIZE` | `logs_size` | `100 mb` | Maximum log file size before rotation |
| `APP_LOGS_COMPRESSION` | `logs_compression` | `zip` | Rotated logs compression format |
| `APP_VIDEO_SOURCE` | `video_source` | `0` | Video source: camera index (`0`) or RTSP URL |
| `APP_VIDEO_WEB_ADDR_PORT` | `video_web_addr_port` | `http://camera-addr:camera-port` | Deprecated (not used directly in current implementation) |

Example `.env` content:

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

### 4. Running the App

```bash
python app/main.py
```

Upon startup, the application will automatically connect to the server via Socket.IO, initialize the camera video feed, and begin rendering checkpoint telemetry in real time.

---

## 🌐 Orbyte System Components

**Orbyte Guard Workstation** is a client application within the open-source **Orbyte Access Control System**:

| Component | Stack | Description | Repository |
| :--- | :--- | :--- | :--- |
| **Orbyte System** | — | Main overview repository and general documentation | [`orbyte-project`](https://github.com/BOD1KK/orbyte-project) |
| **Orbyte Server** | Python, FastAPI, Flask, SQLite, ONNX, OpenCV | Central server, CV service, API, web portal, analytics, and device orchestration | [`orbyte-server`](https://github.com/BOD1KK/orbyte-server) |
| **Orbyte Gateway** | Bare-metal STM32, C/C++, UDP/IP, RS-485 | Transparent `RAW UDP/IP ↔ RAW RS-485` communication gateway with telemetry | [`orbyte-gateway`](https://github.com/BOD1KK/orbyte-gateway) |
| **Orbyte Turnstile** | RTOS ESP32-C6, C/C++, RS-485 | Turnstile demo-stand firmware (with built-in RFID reader) | [`orbyte-turnstile`](https://github.com/BOD1KK/orbyte-turnslite) |
| **Orbyte Client** *(current)* | Python, PyQt6, REST, WebSocket | Cross-platform security guard workstation app | [`orbyte-client`](https://github.com/BOD1KK/orbyte-client) |

---

## 📜 License

The source code for **Orbyte Guard Workstation** is distributed under the **[MIT License](LICENSE)** — feel free to use, study, modify, and deploy it.

> **GUI Framework Note:** The application uses **PyQt6**, distributed by Riverbank Computing under the **GNU GPL v3** license (or a commercial PyQt license). If you plan to distribute compiled binary builds under strictly permissive terms, you must either comply with GPL v3 requirements for the final build or migrate imports to the compatible **PySide6** (LGPL v3).

---

<div align="center">
  <sub>Built for reliable and open physical security. If you found <strong>Orbyte</strong> useful, please give the repository a ⭐!</sub>
</div>
