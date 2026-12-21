import sys
from PyQt6.QtWidgets import QApplication, QMainWindow
from network_client import ServerBridge
from video_worker import VideoWorker
from ui_client import GuardWorkspaceController

from config_manager import config

from loguru import logger
logger.add(config.logs_path, rotation=config.logs_size, compression=config.logs_compression)

# from video_worker import VideoWorker  # Твой поток захвата PyAV / OpenCV

STYLESHEET = """
QMainWindow { background-color: #0D1117; color: #E2E8F0; font-family: 'Segoe UI', Roboto, sans-serif; }
QFrame#Panel { background-color: #161B22; border: 1px solid #30363D; border-radius: 12px; }
QLabel#BadgeNeutral { background: #21262D; color: #94A3B8; padding: 8px 12px; border-radius: 6px; font-weight: bold; }
QLabel#BadgeOnline { background: #064E3B; color: #34D399; padding: 8px 12px; border-radius: 6px; font-weight: bold; }
QLabel#BadgeOffline { background: #7F1D1D; color: #FCA5A5; padding: 8px 12px; border-radius: 6px; font-weight: bold; }
QLabel#BannerIdle { background: #21262D; color: #94A3B8; font-weight: bold; font-size: 14px; border-radius: 8px; }
QLabel#BannerGranted { background: #059669; color: #FFFFFF; font-weight: bold; font-size: 15px; border-radius: 8px; }
QLabel#BannerDenied { background: #DC2626; color: #FFFFFF; font-weight: bold; font-size: 15px; border-radius: 8px; }
QLabel#NoteBox { background: #1E1B18; border: 1px solid #452710; color: #FBBF24; padding: 8px; border-radius: 6px; }
QPushButton { font-weight: bold; border-radius: 8px; border: none; color: white; font-size: 13px; }
QPushButton#BtnSuccess { background: #10B981; }
QPushButton#BtnSuccess:hover { background: #059669; }
QPushButton#BtnDanger { background: #EF4444; }
QPushButton#BtnDanger:hover { background: #DC2626; }
QPushButton#BtnWarning { background: #F59E0B; color: #111827; }
QPushButton:disabled { background: #21262D; color: #475569; }
"""

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = QMainWindow()
    window.setWindowTitle("OrbitSystem — АРМ Охранника")
    window.resize(1280, 760)
    window.setStyleSheet(STYLESHEET)

    bridge = ServerBridge(
        server_url=f"{config.server_proto}://{config.server_addr}:{config.server_port}/",
        api_token=config.auth_token,
        turnstile_id=config.turn_id
    )
    ui_ctrl = GuardWorkspaceController(window, bridge)

    video_worker = VideoWorker(source=config.video_source)
    video_worker.frame_ready.connect(ui_ctrl.render_video_frame)
    video_worker.start()

    bridge.start()
    window.show()

    exit_code = app.exec()
    bridge.stop()
    video_worker.stop()
    sys.exit(exit_code)
