from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel
from ui.styles import COLORS, DATA_COLORS

class StatusBar(QFrame):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(36)
        self.setStyleSheet(f"""
            background: {COLORS['bg_secondary']};
            border-top: 1px solid {COLORS['border_glow']};
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 16, 0)
        layout.setSpacing(30)

        self.items = {}
        for key, label, color in [
            ("İRTİFA", "İRTİFA", DATA_COLORS["İRTİFA (m)"]),
            ("HIZ",    "HIZ",    DATA_COLORS["HIZ (m/s)"]),
            ("SİNYAL", "SİNYAL GÜCÜ", COLORS["accent_yellow"]),
            ("KAYIP",  "KAYIP",  COLORS["accent_orange"]),
        ]:
            lbl = QLabel(f"{label}  —")
            lbl.setStyleSheet(f"color: {color}; font: 12px 'Segoe UI'; letter-spacing: 1px;")
            layout.addWidget(lbl)
            self.items[key] = lbl

        layout.addStretch()

        mission_lbl = QLabel("MISSION: TEKNOFEST 2026 | ORTA İRTİFA SINIFI")
        mission_lbl.setStyleSheet(f"color: {COLORS['text_dim']}; font: 10px 'Segoe UI';")
        layout.addWidget(mission_lbl)

    def update_data(self, data):
        if not data:
            for key, lbl in self.items.items():
                lbl.setText(f"{key}  —")
            return
            
        alt = data.get("altitude")
        if alt is None:
            self.items["İRTİFA"].setText("İRTİFA  —")
        else:
            self.items["İRTİFA"].setText(f"İRTİFA  {alt:.0f} m")

        vel = data.get("velocity")
        if vel is None:
            self.items["HIZ"].setText("HIZ  —")
        else:
            self.items["HIZ"].setText(f"HIZ  {vel:.1f} m/s")

        sig = data.get("sinyal_gücü")
        if sig is None:
            self.items["SİNYAL"].setText("SİNYAL GÜCÜ  —")
        else:
            self.items["SİNYAL"].setText(f"SİNYAL GÜCÜ  {sig} dBm")

        loss = data.get("paket_kaybi")
        if loss is None:
            self.items["KAYIP"].setText("KAYIP  —")
        else:
            self.items["KAYIP"].setText(f"KAYIP  {loss:.2f}%")
