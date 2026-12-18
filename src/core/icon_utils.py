import sys
from pathlib import Path

from PySide6.QtCore import QFileInfo, QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)

try:
    from PySide6.QtGui import QFileIconProvider
except ImportError:
    from PySide6.QtWidgets import QFileIconProvider

from core.config import APP_DIR


def _resource_candidates() -> list[Path]:
    paths = []
    if hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)
        paths.extend([
            base / "resources" / "app.ico",
            base / "resources" / "app.png",
            base / "app.ico",
            base / "app.png",
        ])
    src_root = Path(__file__).resolve().parents[1]
    paths.extend([
        src_root / "resources" / "app.ico",
        src_root / "resources" / "app.png",
        APP_DIR / "app.ico",
        APP_DIR / "app.png",
    ])
    return paths


def _draw_fallback_icon(size: int = 256) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    # фон-круг
    bg = QLinearGradient(0, 0, 0, size)
    bg.setColorAt(0.0, QColor("#2b2f38"))
    bg.setColorAt(1.0, QColor("#14171c"))
    p.setBrush(QBrush(bg))
    p.setPen(QPen(QColor("#3c4250"), size * 0.025))
    p.drawEllipse(QRectF(size * 0.04, size * 0.04, size * 0.92, size * 0.92))

    cx = size * 0.5
    cy = size * 0.48

    # развевающиеся белые волосы
    hair = QPainterPath()
    hair.moveTo(cx - size * 0.28, cy - size * 0.14)
    hair.cubicTo(cx - size * 0.34, cy - size * 0.34, cx - size * 0.05, cy - size * 0.42, cx + size * 0.08, cy - size * 0.32)
    hair.cubicTo(cx + size * 0.28, cy - size * 0.38, cx + size * 0.40, cy - size * 0.18, cx + size * 0.26, cy - size * 0.06)
    hair.cubicTo(cx + size * 0.36, cy + size * 0.02, cx + size * 0.24, cy + size * 0.14, cx + size * 0.14, cy + size * 0.12)
    hair.lineTo(cx + size * 0.10, cy + size * 0.24)
    hair.lineTo(cx - size * 0.12, cy + size * 0.24)
    hair.lineTo(cx - size * 0.18, cy + size * 0.10)
    hair.cubicTo(cx - size * 0.34, cy + size * 0.04, cx - size * 0.32, cy - size * 0.04, cx - size * 0.28, cy - size * 0.14)

    p.setPen(QPen(QColor("#b8bcc6"), size * 0.012))
    p.setBrush(QBrush(QColor("#f2f3f7")))
    p.drawPath(hair)

    # пряди
    p.setPen(QPen(QColor("#cfd3dc"), size * 0.01))
    for i in range(6):
        start_x = cx - size * 0.2 + i * size * 0.07
        start_y = cy - size * 0.24 + (i % 2) * size * 0.03
        path = QPainterPath()
        path.moveTo(start_x, start_y)
        path.quadTo(start_x - size * 0.05, start_y - size * 0.12, start_x + size * 0.04, start_y - size * 0.18)
        p.drawPath(path)

    # лицо
    face = QPainterPath()
    face.moveTo(cx - size * 0.11, cy - size * 0.06)
    face.cubicTo(cx - size * 0.12, cy + size * 0.10, cx - size * 0.05, cy + size * 0.20, cx + size * 0.02, cy + size * 0.22)
    face.cubicTo(cx + size * 0.09, cy + size * 0.20, cx + size * 0.14, cy + size * 0.08, cx + size * 0.13, cy - size * 0.06)
    face.closeSubpath()
    p.setBrush(QBrush(QColor("#f7f8fb")))
    p.setPen(QPen(QColor("#c2c7d2"), size * 0.01))
    p.drawPath(face)

    # красные глаза
    glow = QRadialGradient(QPointF(cx - size * 0.045, cy + size * 0.03), size * 0.09)
    glow.setColorAt(0.0, QColor(255, 60, 60, 220))
    glow.setColorAt(1.0, QColor(220, 20, 20, 0))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(glow))
    p.drawEllipse(QPointF(cx - size * 0.045, cy + size * 0.03), size * 0.075, size * 0.05)

    p.setBrush(QBrush(QColor("#e52424")))
    p.drawEllipse(QPointF(cx - size * 0.045, cy + size * 0.03), size * 0.032, size * 0.018)

    # рубашка и галстук
    shirt = QPolygonF([
        QPointF(cx - size * 0.26, size * 0.92),
        QPointF(cx - size * 0.13, cy + size * 0.22),
        QPointF(cx + size * 0.02, cy + size * 0.28),
        QPointF(cx + size * 0.17, cy + size * 0.22),
        QPointF(cx + size * 0.27, size * 0.92),
    ])
    p.setBrush(QBrush(QColor("#e8eaef")))
    p.setPen(QPen(QColor("#b4b9c4"), size * 0.01))
    p.drawPolygon(shirt)

    tie = QPolygonF([
        QPointF(cx - size * 0.025, cy + size * 0.24),
        QPointF(cx + size * 0.025, cy + size * 0.24),
        QPointF(cx + size * 0.05, size * 0.88),
        QPointF(cx, size * 0.94),
        QPointF(cx - size * 0.05, size * 0.88),
    ])
    p.setBrush(QBrush(QColor("#1d2b4f")))
    p.setPen(QPen(QColor("#11182c"), size * 0.008))
    p.drawPolygon(tie)

    p.setPen(QPen(QColor("#d9a825"), size * 0.012))
    for i in range(4):
        y = cy + size * 0.32 + i * size * 0.11
        p.drawLine(
            QPointF(cx - size * 0.04, y + size * 0.03),
            QPointF(cx + size * 0.04, y - size * 0.01),
        )

    p.end()
    return pm


def ensure_app_icon() -> QIcon:
    for path in _resource_candidates():
        if path.exists() and path.is_file():
            icon = QIcon(str(path))
            if not icon.isNull():
                return icon

    pm = _draw_fallback_icon(256)
    APP_DIR.mkdir(parents=True, exist_ok=True)
    out_path = APP_DIR / "app.png"
    try:
        pm.save(str(out_path), "PNG")
    except Exception:
        pass
    return QIcon(pm)


def get_file_icon(path_str: str, size: int = 24) -> QIcon:
    raw = (path_str or "").strip().strip('"').strip("'")
    if raw:
        p = Path(raw)
        if p.exists():
            try:
                provider = QFileIconProvider()
                icon = provider.icon(QFileInfo(str(p)))
                if not icon.isNull():
                    return icon
            except Exception:
                pass
    return ensure_app_icon()