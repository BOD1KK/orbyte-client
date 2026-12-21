import os
import platform
import time
import cv2
from loguru import logger
from PyQt6.QtCore import QThread, pyqtSignal


class VideoWorker(QThread):

    frame_ready = pyqtSignal(object)          # Кадр (numpy BGR) для ui_ctrl.render_video_frame
    stream_status = pyqtSignal(bool, str)     # (is_online, статусное сообщение)

    def __init__(self, source: int | str = 0):
        super().__init__()
        self.source = source
        self._running = True

    def _open_capture(self) -> cv2.VideoCapture:
        # 1. Если в конфиге число (0, 1) или строка из цифр ("0", "1") — это USB / встроенная камера
        if isinstance(self.source, int) or (isinstance(self.source, str) and self.source.isdigit()):
            cam_idx = int(self.source)
            logger.info(f"Подключение к локальной/USB камере #{cam_idx}...")

            if platform.system() == "Windows":
                cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
            else:
                cap = cv2.VideoCapture(cam_idx, cv2.CAP_V4L2)

            # Снижаем буфер до 1 кадра, чтобы не было задержки на вебке
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return cap

        if isinstance(self.source, str) and self.source.startswith("/dev/video"):
            logger.info(f"Подключение к V4L2 устройству {self.source}...")
            cap = cv2.VideoCapture(self.source, cv2.CAP_V4L2)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return cap

        logger.info(f"Подключение к сетевому потоку: {self.source}")
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
        cap = cv2.VideoCapture(str(self.source), cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    def run(self):
        cap = None
        while self._running:
            if cap is None or not cap.isOpened():
                self.stream_status.emit(False, "ПОДКЛЮЧЕНИЕ К КАМЕРЕ...")
                cap = self._open_capture()

                if not cap.isOpened():
                    logger.warning(f"Не удалось открыть камеру ({self.source}). Повтор через 3 сек...")
                    self.stream_status.emit(False, "КАМЕРА НЕДОСТУПНА")
                    cap.release()
                    cap = None
                    time.sleep(3)
                    continue

                logger.success(f"Видеопоток запущен ({self.source})")
                self.stream_status.emit(True, "КАМЕРА: LIVE")

            ret, frame = cap.read()
            if not ret or frame is None:
                logger.warning("Потерян сигнал с камеры. Переподключение...")
                self.stream_status.emit(False, "ПОТЕРЯ СИГНАЛА...")
                cap.release()
                cap = None
                time.sleep(1)
                continue

            self.frame_ready.emit(frame)
            self.msleep(10)

        if cap is not None:
            cap.release()

    def stop(self):
        self._running = False
        self.wait()