import ctypes
import threading
import sys
from PySide6.QtCore import Qt, QSize, QEvent
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox, QFrame,
    QRadioButton, QButtonGroup, QProgressBar
)
from PySide6.QtGui import QFont, QPixmap, QPainter

from DEPOSIT_New import run_quatrequ_config  # <-- ton module

# ---------------------------------------------------------
#   Activation effet Mica Windows 11
# ---------------------------------------------------------
def enable_mica_effect(hwnd):
    DWMWA_SYSTEMBACKDROP_TYPE = 38
    DWMWA_USE_IMMERSIVE_DARK_MODE = 20

    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        hwnd, DWMWA_SYSTEMBACKDROP_TYPE,
        ctypes.byref(ctypes.c_int(2)), ctypes.sizeof(ctypes.c_int(2))
    )

    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE,
        ctypes.byref(ctypes.c_int(1)), ctypes.sizeof(ctypes.c_int(1))
    )


# ---------------------------------------------------------
#   Événement envoyé depuis le thread pour la progression
# ---------------------------------------------------------
class ProgressEvent(QEvent):
    EVENT_TYPE = QEvent.Type(QEvent.registerEventType())
    def __init__(self, it, niter):
        super().__init__(ProgressEvent.EVENT_TYPE)
        self.it = it
        self.niter = niter


# ---------------------------------------------------------
#   Événement de fin de simulation
# ---------------------------------------------------------
class LambdaEvent(QEvent):
    EVENT_TYPE = QEvent.Type(QEvent.registerEventType())
    def __init__(self, func):
        super().__init__(LambdaEvent.EVENT_TYPE)
        self.func = func
    def dispatch(self):
        self.func()


# ---------------------------------------------------------
#                   Interface IHM
# ---------------------------------------------------------
class QuatreQuUI(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Simulation QuatreQu")
        self.resize(1280, 720)
        self.setAttribute(Qt.WA_TranslucentBackground)

        # Image de fond
        self.bg = QPixmap("avion.jpg")

        root = QVBoxLayout(self)
        root.setContentsMargins(40, 40, 40, 40)

        # Carte translucide
        self.card = QFrame()
        self.card.setStyleSheet("""
            QFrame {
                background-color: rgba(35, 35, 35, 150);
                border-radius: 20px;
                border: 1px solid rgba(255,255,255,0.25);
            }
            QLabel { color: white; }
            QLineEdit {
                padding: 6px;
                color: white;
                background-color: rgba(255,255,255,0.15);
                border: 1px solid rgba(255,255,255,0.35);
                border-radius: 8px;
            }
            QRadioButton { color: white; }
            QPushButton {
                background-color: #3399ff;
                padding: 8px 14px;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #4dabff;
            }
        """)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(25, 25, 25, 25)

        # Titre
        title = QLabel("Paramètres Simulation")
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        card_layout.addWidget(title)

        # Reprise 0/1
        reprise_lbl = QLabel("Reprise (0 ou 1) :")
        reprise_lbl.setFont(QFont("Segoe UI", 12))
        row_rep = QHBoxLayout()
        row_rep.addWidget(reprise_lbl)

        self.radio_0 = QRadioButton("0")
        self.radio_1 = QRadioButton("1")
        self.radio_0.setChecked(True)

        group = QButtonGroup(self)
        group.addButton(self.radio_0)
        group.addButton(self.radio_1)

        row_rep.addWidget(self.radio_0)
        row_rep.addWidget(self.radio_1)
        row_rep.addStretch()
        card_layout.addLayout(row_rep)

        # Champs dt / duree / niter
        self.inputs = {}

        def add_row(label, key):
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setFixedWidth(190)
            entry = QLineEdit()
            self.inputs[key] = entry
            row.addWidget(lbl)
            row.addWidget(entry)
            card_layout.addLayout(row)

        add_row("Pas de temps (s)", "dt")
        add_row("Durée (s)", "duree")
        add_row("Itérations (opt.)", "niter")

        # Progression
        self.progress_label = QLabel("Progression : 0 / 0")
        self.progress_label.setFont(QFont("Segoe UI", 11))
        self.progress_label.setStyleSheet("color: white;")
        card_layout.addWidget(self.progress_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setStyleSheet("""
            QProgressBar {
                background-color: rgba(255,255,255,0.2);
                border-radius: 10px;
                color: white;
                text-align: center;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #4dabff;
                border-radius: 10px;
            }
        """)
        card_layout.addWidget(self.progress)

        # Bouton
        self.btn = QPushButton("Lancer la simulation")
        self.btn.clicked.connect(self.launch)
        self.btn.setFont(QFont("Segoe UI", 12, QFont.Bold))
        card_layout.addWidget(self.btn)

        root.addWidget(self.card, alignment=Qt.AlignCenter)


    # ----------------------------------------------------------------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        scaled = self.bg.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        painter.drawPixmap(0, 0, scaled)

    # ----------------------------------------------------------------------
    def showEvent(self, event):
        enable_mica_effect(self.winId().__int__())
        super().showEvent(event)

    # ----------------------------------------------------------------------
    def eventFilter(self, obj, event):
        if event.type() == LambdaEvent.EVENT_TYPE:
            event.dispatch()
            return True

        if event.type() == ProgressEvent.EVENT_TYPE:
            self.update_progress(event.it, event.niter)
            return True

        return super().eventFilter(obj, event)

    # ----------------------------------------------------------------------
    def update_progress(self, it, niter):
        pct = int((it / niter) * 100)
        self.progress.setValue(pct)
        self.progress_label.setText(f"Progression : {it} / {niter}")

    # ----------------------------------------------------------------------
    def launch(self):
        try:
            krep = 1 if self.radio_1.isChecked() else 0
            dt = float(self.inputs["dt"].text())
            duree = float(self.inputs["duree"].text())
            raw = self.inputs["niter"].text().strip()
            niter_override = int(raw) if raw else None
        except ValueError:
            QMessageBox.critical(self, "Erreur", "Entrées invalides.")
            return

        self.btn.setEnabled(False)
        self.btn.setText("En cours...")

        # Démarrage du thread
        thread = threading.Thread(
            target=self.run_simulation,
            args=(dt, duree, krep, niter_override),
            daemon=True
        )
        thread.start()

    # ----------------------------------------------------------------------
    def run_simulation(self, dt, duree, krep, niter_override):
        """
        Exécution dans un thread séparé + hooks de progression
        """

        # On insère un hook dans DEPOSIT_New
        def callback_progress(it, niter):
            try:
                QApplication.instance().postEvent(
                    self, ProgressEvent(it, niter)
                )
            except:
                pass

        try:
            out = run_quatrequ_config(
                dt=dt,
                duree=duree,
                krep=krep,
                niter_override=niter_override,
                nimod=1,
                callback_progress=lambda it, niter: QApplication.instance().postEvent(
                    self, ProgressEvent(it, niter)
                )
            )

            msg = f"Simulation terminée.\nSortie : {out}"

        except Exception as e:
            msg = f"Erreur :\n{e}"

        QApplication.instance().postEvent(
            self, LambdaEvent(lambda: self.finish(msg))
        )

    # ----------------------------------------------------------------------
    def finish(self, msg):
        self.btn.setEnabled(True)
        self.btn.setText("Lancer la simulation")
        QMessageBox.information(self, "Résultat", msg)


# ---------------------------------------------------------
#        MAIN
# ---------------------------------------------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    ui = QuatreQuUI()
    app.installEventFilter(ui)
    ui.show()
    sys.exit(app.exec())