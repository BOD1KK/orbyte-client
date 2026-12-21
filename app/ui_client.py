import base64
from datetime import datetime
import cv2
from PyQt6.QtCore import QObject, Qt, QTimer
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton,
    QScrollArea, QSizePolicy, QVBoxLayout, QWidget
)

from network_client import ServerBridge


class GuardWorkspaceController(QObject):


    def __init__(self, window: QMainWindow, bridge: ServerBridge):
        super().__init__()
        self.window = window
        self.bridge = bridge

        self.is_blocked = False
        self.has_sticky_alert = False  # Флаг фиксации тревоги/отказа на экране
        self.history_items = []

        # Таймер автосброса карточки после УСПЕШНОГО прохода
        self.reset_timer = QTimer(self)
        self.reset_timer.setSingleShot(True)
        self.reset_timer.timeout.connect(self.reset_verification_card)

        self.build_grid()
        self.bind_signals()

    def build_grid(self):
        """Формирует 2-колоночную адаптивную сетку главного окна."""
        central = QWidget()
        self.window.setCentralWidget(central)

        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(16)

        left_col = QVBoxLayout()
        left_col.setSpacing(12)

        # 1. Верхняя панель телеметрии (Связь с сервером + Статус турникета)
        top_bar = QHBoxLayout()
        self.lbl_server_status = QLabel("СЕРВЕР: ПОДКЛЮЧЕНИЕ...")
        self.lbl_server_status.setObjectName("BadgeNeutral")

        self.lbl_gate_status = QLabel("ТУРНИКЕТ: ЗАКРЫТ (ОХРАНА)")
        self.lbl_gate_status.setObjectName("BadgeNeutral")

        top_bar.addWidget(self.lbl_server_status, stretch=1)
        top_bar.addWidget(self.lbl_gate_status, stretch=2)
        left_col.addLayout(top_bar)

        # 2. Контейнер видеопотока
        video_card = QFrame()
        video_card.setObjectName("Panel")
        video_vbox = QVBoxLayout(video_card)
        video_vbox.setContentsMargins(8, 8, 8, 8)

        self.video_label = QLabel("Ожидание видеопотока...")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setMinimumSize(480, 320)
        self.video_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.video_label.setStyleSheet("background: #080A0D; border-radius: 8px; color: #64748B;")
        video_vbox.addWidget(self.video_label)
        left_col.addWidget(video_card, stretch=4)

        # 3. Панель ручного управления турникетом
        controls_card = QFrame()
        controls_card.setObjectName("Panel")
        controls_hbox = QHBoxLayout(controls_card)
        controls_hbox.setContentsMargins(12, 12, 12, 12)
        controls_hbox.setSpacing(12)

        self.btn_open = QPushButton("РАЗОВЫЙ ПРОХОД")
        self.btn_open.setObjectName("BtnSuccess")
        self.btn_open.setMinimumHeight(48)

        self.btn_block = QPushButton("ЗАБЛОКИРОВАТЬ")
        self.btn_block.setObjectName("BtnDanger")
        self.btn_block.setMinimumHeight(48)

        self.btn_reset_alert = QPushButton("СБРОС ТРЕВОГИ")
        self.btn_reset_alert.setObjectName("BtnWarning")
        self.btn_reset_alert.setMinimumHeight(48)
        self.btn_reset_alert.setEnabled(False)

        controls_hbox.addWidget(self.btn_open, stretch=2)
        controls_hbox.addWidget(self.btn_block, stretch=2)
        controls_hbox.addWidget(self.btn_reset_alert, stretch=1)
        left_col.addWidget(controls_card)

        root_layout.addLayout(left_col, stretch=65)

        # ================= ПРАВАЯ ЗОНА (35% ширины): Карточка + Лента =================
        right_panel = QFrame()
        right_panel.setObjectName("Panel")
        right_panel.setMinimumWidth(360)
        right_col = QVBoxLayout(right_panel)
        right_col.setContentsMargins(16, 16, 16, 16)
        right_col.setSpacing(12)

        # Баннер решения (Доступ разрешен / Отказ / Ожидание)
        self.decision_banner = QLabel("ОЖИДАНИЕ ПРОХОДА")
        self.decision_banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.decision_banner.setMinimumHeight(44)
        self.decision_banner.setObjectName("BannerIdle")
        right_col.addWidget(self.decision_banner)

        # Сравнение фото: Эталон из БД vs Факт с камеры
        photos_hbox = QHBoxLayout()
        photos_hbox.setSpacing(10)

        self.photo_db = self._create_photo_box("ФОТО В БАЗЕ")
        self.photo_cam = self._create_photo_box("КАДР С КАМЕРЫ")
        photos_hbox.addWidget(self.photo_db)
        photos_hbox.addWidget(self.photo_cam)
        right_col.addLayout(photos_hbox)

        # Текстовые поля карточки
        self.lbl_name = QLabel("ФИО: —")
        self.lbl_name.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF;")
        self.lbl_name.setWordWrap(True)

        self.lbl_meta = QLabel("Роль / Группа: —")
        self.lbl_meta.setStyleSheet("font-size: 13px; color: #94A3B8;")

        self.lbl_note = QLabel("Особые отметки: нет")
        self.lbl_note.setWordWrap(True)
        self.lbl_note.setObjectName("NoteBox")

        right_col.addWidget(self.lbl_name)
        right_col.addWidget(self.lbl_meta)
        right_col.addWidget(self.lbl_note)

        # Лента последних проходов
        history_header = QLabel("ПОСЛЕДНИЕ СОБЫТИЯ")
        history_header.setStyleSheet("font-size: 12px; font-weight: bold; color: #64748B; margin-top: 8px;")
        right_col.addWidget(history_header)

        self.history_scroll = QScrollArea()
        self.history_scroll.setWidgetResizable(True)
        self.history_scroll.setStyleSheet("background: transparent; border: none;")

        self.history_container = QWidget()
        self.history_layout = QVBoxLayout(self.history_container)
        self.history_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.history_layout.setSpacing(6)
        self.history_layout.setContentsMargins(0, 0, 0, 0)
        self.history_scroll.setWidget(self.history_container)

        right_col.addWidget(self.history_scroll, stretch=1)
        root_layout.addWidget(right_panel, stretch=35)

    def _create_photo_box(self, placeholder: str) -> QLabel:
        lbl = QLabel(placeholder)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setMinimumSize(140, 160)
        lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lbl.setStyleSheet(
            "background: #0D1117; border: 1px dashed #30363D; "
            "border-radius: 8px; color: #475569; font-size: 11px; font-weight: bold;"
        )
        return lbl

    def bind_signals(self):
        """Связывает кнопки UI и входящие события от ServerBridge."""
        # Кнопки охранника -> REST команды на сервер
        self.btn_open.clicked.connect(lambda: self.bridge.send_turnstile_command("open"))
        self.btn_block.clicked.connect(self._on_toggle_block)
        self.btn_reset_alert.clicked.connect(self._on_reset_alert)

        # События от сервера -> Обновление UI
        self.bridge.connection_changed.connect(self._on_connection_changed)
        self.bridge.access_granted.connect(self._on_access_granted)
        self.bridge.access_denied.connect(self._on_access_denied)
        self.bridge.turnstile_updated.connect(self._on_turnstile_updated)

    # --- ОБРАБОТКА ВИДЕОПОТОКА ---

    def render_video_frame(self, frame):
        """Безопасная отрисовка кадра без утечек памяти и рекурсивного растяжения."""
        if frame is None:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
        pixmap = QPixmap.fromImage(qimg).scaled(
            self.video_label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.video_label.setPixmap(pixmap)

    # --- ОБРАБОТКА СОБЫТИЙ СЕРВЕРА ---

    def _on_connection_changed(self, is_online: bool, text: str):
        self.lbl_server_status.setText(text)
        self.lbl_server_status.setObjectName("BadgeOnline" if is_online else "BadgeOffline")
        self._repolish(self.lbl_server_status)

    def _on_access_granted(self, data: dict):
        self.reset_timer.stop()
        self.has_sticky_alert = False
        self.btn_reset_alert.setEnabled(False)

        name = data.get("name", "Неизвестно")
        role = data.get("role", "Пользователь")
        group = data.get("group", "—")
        course = data.get("course", "N/A")
        gender = data.get("gender", "N/A")
        birth_date = data.get("birth_date", "N/A")
        confidence = data.get("confidence", 0.0)

        note = data.get("note") or f"Курс: {course} | Пол: {gender} | Уверенность: {confidence}%"
        self.decision_banner.setText(f"ДОСТУП РАЗРЕШЕН ({confidence}%)")
        self.decision_banner.setObjectName("BannerGranted")
        self._repolish(self.decision_banner)

        self.lbl_name.setText(name)
        self.lbl_meta.setText(f"{role} • Группа: {group} • Дата рожд.: {birth_date}")
        self.lbl_note.setText(f"Информация: {note}")

        self._set_base64_photo(self.photo_db, data.get("profile_image"), "НЕТ ФОТО В БД")
        self._set_base64_photo(self.photo_cam, data.get("camera_image"), "НЕТ КАДРА")

        self._push_history_item(name, f"{role} ({group}) — {confidence}%", allowed=True)
        # Успешный проход сбрасываем через 5 секунд
        self.reset_timer.start(5000)

    def _on_access_denied(self, data: dict):
        self.reset_timer.stop()
        self.has_sticky_alert = True
        self.btn_reset_alert.setEnabled(True)

        reason = data.get("reason", "Неизвестное лицо")
        name = data.get("name", "НЕИЗВЕСТНЫЙ")
        confidence = data.get("confidence", 0.0)

        self.decision_banner.setText(f"ОТКАЗ: {reason.upper()} ({confidence}%)")
        self.decision_banner.setObjectName("BannerDenied")
        self._repolish(self.decision_banner)

        self.lbl_name.setText(name)
        self.lbl_meta.setText("Доступ запрещен системой")
        self.lbl_note.setText(f"Причина: {reason} | Уверенность: {confidence}%")

        self._set_base64_photo(self.photo_db, data.get("profile_image"), "НЕ НАЙДЕН В БД")
        self._set_base64_photo(self.photo_cam, data.get("camera_image"), "НЕТ КАДРА")

        self._push_history_item(name, f"{reason} ({confidence}%)", allowed=False)


    def _on_access_denied(self, data: dict):
            self.reset_timer.stop()
            self.has_sticky_alert = True
            
            self.btn_reset_alert.setEnabled(True)

            reason = data.get("reason", "Неизвестное лицо")
            name = data.get("name", "НЕИЗВЕСТНЫЙ")
            confidence = data.get("confidence", 0.0)

            self.decision_banner.setText(f"ОТКАЗ: {reason.upper()} ({confidence}%)")
            self.decision_banner.setObjectName("BannerDenied")
            self._repolish(self.decision_banner)

            self.lbl_name.setText(name)
            self.lbl_meta.setText("Доступ запрещен системой")
            self.lbl_note.setText(f"Причина: {reason} | Уверенность: {confidence}%")

            self._set_base64_photo(self.photo_db, data.get("profile_image"), "НЕ НАЙДЕН В БД")
            self._set_base64_photo(self.photo_cam, data.get("camera_image"), "НЕТ КАДРА")

            self._push_history_item(name, f"{reason} ({confidence}%)", allowed=False)

    def _on_turnstile_updated(self, data: dict):
        gate_status = data.get("gateway_status", "OFFLINE")
        net_status = data.get("turnslite_net_status", "OFFLINE")
        turn_status = data.get("turnslite_status", "UNKNOWN")
        ping = data.get("rtt_ms", 0)

        # Переводим статус турникета на русский для удобства охранника
        status_map = {
            "WAIT": "ОЖИДАНИЕ",
            "GATE_OPEN": "ОТКРЫТ",
            "GATE_BLOCKED": "ЗАБЛОКИРОВАН",
            "PASS_SUCCESS": "ПРОХОД ЗАВЕРШЕН",
            "PASS_NOT_COMPLETED": "ПРОХОД НЕ БЫЛ ЗАВЕРШЕН",
            "FACE_RECOGNIZE_TRIG": "АНАЛИЗ ЛИЦА"
        }
        human_turn_status = status_map.get(turn_status.upper())

        # Формируем итоговую строку для плашки
        text = f"Шлюз: {gate_status} | Турникет: {net_status} | Режим: {human_turn_status} (отклик ~{ping:.0f}мс)"
        
        # Зеленый, если оба модуля сети онлайн, иначе красный
        is_online = (gate_status == "ONLINE" and net_status == "ONLINE")
        style_id = "BadgeOnline" if is_online else "BadgeOffline"
        
        self.lbl_gate_status.setText(text)
        self.lbl_gate_status.setObjectName(style_id)
        self._repolish(self.lbl_gate_status)

        # Если пришла тревога — фиксируем её на экране
        if turn_status.lower() == "alarm":
            self.has_sticky_alert = True
            self.btn_reset_alert.setEnabled(True)

    # --- РУЧНЫЕ ДЕЙСТВИЯ ОХРАННИКА ---

    def _on_toggle_block(self):
        self.is_blocked = not self.is_blocked
        if self.is_blocked:
            self.bridge.send_turnstile_command("block")
            #self.btn_block.setText("РАЗБЛОКИРОВАТЬ")
            #self.btn_block.setObjectName("BtnWarning")
        #else:
            #self.bridge.send_turnstile_command("open")
            #self.btn_block.setText("ЗАБЛОКИРОВАТЬ")
            #self.btn_block.setObjectName("BtnDanger")
        #self._repolish(self.btn_block)

    def _on_reset_alert(self):
        self.has_sticky_alert = False
        self.btn_reset_alert.setEnabled(False)
        self.bridge.send_turnstile_command("reset_alarm")
        self.reset_verification_card()

    def reset_verification_card(self):
        if self.has_sticky_alert:
            return
        self.decision_banner.setText("ОЖИДАНИЕ ПРОХОДА")
        self.decision_banner.setObjectName("BannerIdle")
        self._repolish(self.decision_banner)

        self.lbl_name.setText("ФИО: —")
        self.lbl_meta.setText("Роль / Группа: —")
        self.lbl_note.setText("Особые отметки: нет")
        self.photo_db.clear()
        self.photo_db.setText("ФОТО В БАЗЕ")
        self.photo_cam.clear()
        self.photo_cam.setText("КАДР С КАМЕРЫ")

    # --- ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ ---

    def _push_history_item(self, title: str, subtitle: str, allowed: bool):
        timestamp = datetime.now().strftime("%H:%M:%S")
        color = "#10B981" if allowed else "#EF4444"

        row = QFrame()
        row.setStyleSheet(
            f"background: #161B22; border-left: 4px solid {color}; "
            "border-radius: 6px; padding: 6px;"
        )
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(8, 4, 8, 4)

        text_lbl = QLabel(f"<b>{title}</b><br><span style='color:#94A3B8; font-size:11px;'>{subtitle}</span>")
        time_lbl = QLabel(timestamp)
        time_lbl.setStyleSheet("color: #64748B; font-size: 11px;")

        row_layout.addWidget(text_lbl, stretch=1)
        row_layout.addWidget(time_lbl)

        self.history_layout.insertWidget(0, row)
        # Храним в ленте не более 15 последних записей
        if self.history_layout.count() > 15:
            old_item = self.history_layout.takeAt(self.history_layout.count() - 1)
            if old_item and old_item.widget():
                old_item.widget().deleteLater()

    def _set_base64_photo(self, label: QLabel, b64_str: str | None, fallback: str):
        if not b64_str:
            label.clear()
            label.setText(fallback)
            return
        try:
            # Отрезаем заголовок data:image/jpeg;base64, если он есть
            raw_b64 = b64_str.split(",")[-1]
            img_bytes = base64.b64decode(raw_b64)
            pixmap = QPixmap()
            if pixmap.loadFromData(img_bytes):
                label.setPixmap(pixmap.scaled(
                    label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                ))
                return
        except Exception:
            pass
        label.setText(fallback)

    @staticmethod
    def _repolish(widget):
        widget.style().unpolish(widget)
        widget.style().polish(widget)