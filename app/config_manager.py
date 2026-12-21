from pydantic_settings import BaseSettings, SettingsConfigDict
from loguru import logger

class Settings(BaseSettings):
    # Server config
    server_proto: str = "http"
    server_addr: str = "127.0.0.1"
    server_port: int = 5000
    auth_token: str = "API_KEY"
    api_security: str = "/api/v1/security/"

    turn_id: int = 1

    base_directory: str = "." # base work directory, defoult - .
    data_path: str = "/data" # all datas saving path
    logs_path: str = "application.log"
    logs_size: str = "100 mb"
    logs_compression: str = "zip"

    video_source:  str = "rtsp://192.168.0.72:8554/live" # 0 is deofoult camera in linux
    video_web_addr_port: str = f"http://192.168.0.72:4444" # if use video_mode "usb" this param not used.


    # Настройки поведения Pydantic
    model_config = SettingsConfigDict(
        env_file=".env",              # Автоматически подтянет переменные из .env файла (если он есть)
        env_file_encoding="utf-8",
        env_prefix="APP_",            # Префикс для переменных окружения (например, APP_PORT=8080)
        extra="ignore"                # Игнорировать лишние поля, если они есть в окружении/файле
    )

try:
    config = Settings()
    logger.success("Config successfully loaded via Pydantic!")
except Exception as e:
    logger.error(f"Error loading configuration: {e}")
    raise
