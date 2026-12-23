import math
import random

from PyQt5.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt5.QtGui import (QImage, QPainter, QColor, QTransform, QBrush,
                         QRadialGradient, QConicalGradient)
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QCheckBox, QApplication,
                             QSlider, QGridLayout, QTabWidget, QColorDialog)
from krita import Krita, DockWidget

LAYER_NAME = "Foil"   # everything on this layer is treated as foil
MAX_SIDE = 1400        # preview texture size
MAX_TILT = 40         # max tilt, degrees


def make_grain(seed, dot, count, size=256):
    """Tileable texture with white sparkles on a transparent background."""
    rnd = random.Random(seed)
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    for _ in range(count):
        x, y = rnd.randrange(size), rnd.randrange(size)
        p.setBrush(QColor(255, 255, 255, rnd.randrange(60, 255)))
        # repeat dots that cross an edge, so the tiles have no seams
        for ox in ([0, -size] if x + dot > size else [0]):
            for oy in ([0, -size] if y + dot > size else [0]):
                if dot <= 2:
                    p.drawRect(x + ox, y + oy, dot, dot)
                else:
                    p.drawEllipse(x + ox, y + oy, dot, dot)
    p.end()
    return img


class Card(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(220, 240)
        self.base = None
        self.mask = None
        self.tx = self.ty = 0.0
        self.holo = False
        self.message = "No open document"
        self.last = None
        self.zoom = 1.0
        self.pan = QPointF(0, 0)
        self.light_x, self.light_y = 0.35, 0.3   # 0..1 across the card
        self.brightness = 0.7
        self.light_size = 0.6
        self.light_color = QColor(255, 244, 214)
        self.on_light_moved = None
        self.grain_opacity = 1.0
        self.set_grain(3, 2600)

    def set_grain(self, dot, count):
        self.grain_a = make_grain(1, dot, count)
        self.grain_b = make_grain(2, dot, count)
        self.update()

    def compose(self):
        w, h = self.base.width(), self.base.height()
        card = self.base.copy()
        nx, ny = self.tx / MAX_TILT, self.ty / MAX_TILT
        if self.mask is not None:
            phase = ny + 0.7 * nx
            diag = math.hypot(w, h)
            foil = self.mask.copy()
            full = foil.rect()
            p = QPainter(foil)
            # SourceAtop: paint only where there is already foil
            p.setCompositionMode(QPainter.CompositionMode_SourceAtop)
            # one light source; the reflection slides as the card tilts
            center = QPointF(w * (self.light_x - ny * 0.5),
                             h * (self.light_y + nx * 0.5))

            if self.holo:
                rainbow = QConicalGradient(center, phase * 180)
                for i in range(13):
                    rainbow.setColorAt(i / 12, QColor.fromHsv((i * 60) % 360, 190, 255, 150))
                p.fillRect(full, QBrush(rainbow))

            def alpha(a):
                c = QColor(self.light_color)
                c.setAlpha(int(a))
                return c

            light = QRadialGradient(center, diag * (0.15 + 0.85 * self.light_size))
            light.setColorAt(0, alpha(255 * self.brightness))
            light.setColorAt(0.35, alpha(130 * self.brightness))
            light.setColorAt(0.65, alpha(0))
            p.fillRect(full, QBrush(light))

            shade = QRadialGradient(center, diag)
            shade.setColorAt(0.25, QColor(30, 15, 0, 0))
            shade.setColorAt(1, QColor(30, 15, 0, 150))
            p.fillRect(full, QBrush(shade))

            # two grain layers twinkle in turn
            for grain, offset in ((self.grain_a, 0.0), (self.grain_b, math.pi / 2)):
                p.setOpacity(self.grain_opacity * abs(math.sin(phase * 5 + offset)))
                p.fillRect(full, QBrush(grain))
            p.end()

            p = QPainter(card)
            p.drawImage(0, 0, foil)
            p.end()

        return card

    def view(self):
        """3D transform of the card and its rectangle before the transform."""
        w, h = self.base.width(), self.base.height()
        scale = 0.8 * min(self.width() / w, self.height() / h) * self.zoom
        t = QTransform()
        t.translate(self.width() / 2 + self.pan.x(), self.height() / 2 + self.pan.y())
        t.rotate(self.tx, Qt.XAxis)
        t.rotate(self.ty, Qt.YAxis)
        return t, QRectF(-w * scale / 2, -h * scale / 2, w * scale, h * scale)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(35, 35, 40))
        if self.base is None:
            p.setPen(Qt.white)
            p.drawText(self.rect(), Qt.AlignCenter | Qt.TextWordWrap, self.message)
            return
        t, rect = self.view()
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.setTransform(t)
        p.drawImage(rect, self.compose())

    def set_zoom(self, zoom, anchor=None):
        zoom = max(0.25, min(8.0, zoom))
        middle = QPointF(self.width() / 2, self.height() / 2)
        point = (anchor if anchor is not None else middle) - middle
        self.pan = point - (point - self.pan) * (zoom / self.zoom)
        self.zoom = zoom
        self.update()

    def reset_view(self):
        self.zoom, self.pan = 1.0, QPointF(0, 0)
        self.tilt(0, 0)

    def wheelEvent(self, e):
        self.set_zoom(self.zoom * 1.2 ** (e.angleDelta().y() / 120), QPointF(e.pos()))
        e.accept()

    def move_light(self, pos):
        if self.base is None:
            return
        t, rect = self.view()
        local = t.inverted()[0].map(QPointF(pos))
        u = (local.x() - rect.x()) / rect.width() + self.ty / MAX_TILT * 0.5
        v = (local.y() - rect.y()) / rect.height() - self.tx / MAX_TILT * 0.5
        self.light_x, self.light_y = max(0, min(1, u)), max(0, min(1, v))
        if self.on_light_moved:
            x, y = self.light_x, self.light_y
            self.on_light_moved()
            self.light_x, self.light_y = x, y
        self.update()

    def tilt(self, tx, ty):
        self.tx = max(-MAX_TILT, min(MAX_TILT, tx))
        self.ty = max(-MAX_TILT, min(MAX_TILT, ty))
        self.update()

    def mousePressEvent(self, e):
        self.last = e.pos()
        if e.button() == Qt.RightButton:
            self.move_light(e.pos())

    def mouseMoveEvent(self, e):
        if self.last is None:
            return
        d = e.pos() - self.last
        self.last = e.pos()
        if e.buttons() & Qt.RightButton:
            self.move_light(e.pos())
        elif e.buttons() & Qt.MiddleButton:
            self.pan += QPointF(d)
            self.update()
        else:
            self.tilt(self.tx - d.y() * 0.4, self.ty + d.x() * 0.4)

    def mouseReleaseEvent(self, e):
        self.last = None

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.reset_view()

    def contextMenuEvent(self, e):
        e.accept()   # right button moves the light


class FoilDocker(DockWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Foil Preview (beta)")
        root = QWidget()
        layout = QVBoxLayout(root)
        self.card = Card()
        layout.addWidget(self.card, 1)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        toggle = QPushButton("Hide settings")
        toggle.setCheckable(True)
        layout.addWidget(toggle)
        tabs = QTabWidget()
        layout.addWidget(tabs)

        def hide_settings(hidden):
            tabs.setVisible(not hidden)
            self.status.setVisible(not hidden)
            toggle.setText("Show settings" if hidden else "Hide settings")

        toggle.toggled.connect(hide_settings)

        def page(title):
            widget = QWidget()
            grid = QGridLayout(widget)
            tabs.addTab(widget, title)
            return grid

        view = page("View")
        self.auto = QCheckBox("Auto refresh")
        self.auto.setChecked(True)
        self.sway = QCheckBox("Sway")
        holo = QCheckBox("Holographic")
        button = QPushButton("Refresh")
        zoom_out, zoom_in = QPushButton("Zoom -"), QPushButton("Zoom +")
        reset = QPushButton("Reset view")
        for widget, r, c in ((self.auto, 0, 0), (button, 0, 1), (self.sway, 1, 0),
                             (holo, 1, 1), (zoom_out, 2, 0), (zoom_in, 2, 1)):
            view.addWidget(widget, r, c)
        view.addWidget(reset, 3, 0, 1, 2)
        zoom_out.clicked.connect(lambda: self.card.set_zoom(self.card.zoom / 1.25))
        zoom_in.clicked.connect(lambda: self.card.set_zoom(self.card.zoom * 1.25))
        reset.clicked.connect(self.card.reset_view)

        light = page("Light")
        self.pos_x = self.add_slider(light, 0, "Position X", 0, 100, 35, "%")
        self.pos_y = self.add_slider(light, 1, "Position Y", 0, 100, 30, "%")
        bright = self.add_slider(light, 2, "Brightness", 0, 100, 70, "%")
        size = self.add_slider(light, 3, "Light size", 0, 100, 60, "%")
        self.color_button = QPushButton("Light color...")
        light.addWidget(self.color_button, 4, 0, 1, 3)
        self.pos_x.valueChanged.connect(lambda v: self.set_card("light_x", v / 100))
        self.pos_y.valueChanged.connect(lambda v: self.set_card("light_y", v / 100))
        bright.valueChanged.connect(lambda v: self.set_card("brightness", v / 100))
        size.valueChanged.connect(lambda v: self.set_card("light_size", v / 100))
        self.color_button.clicked.connect(self.pick_color)
        self.card.on_light_moved = self.sync_light
        self.show_color()

        texture = page("Texture")
        self.dot_size = self.add_slider(texture, 0, "Dot size", 1, 16, 3, " px")
        self.density = self.add_slider(texture, 1, "Dot density", 0, 100, 26, "%")
        self.opacity = self.add_slider(texture, 2, "Dot opacity", 0, 100, 100, "%")
        self.dot_size.valueChanged.connect(self.update_grain)
        self.density.valueChanged.connect(self.update_grain)
        self.opacity.valueChanged.connect(self.set_opacity)
        self.setWidget(root)

        holo.toggled.connect(self.set_holo)
        button.clicked.connect(self.refresh)
        self.step = 0
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.auto_refresh)
        self.refresh_timer.start(1500)
        self.sway_timer = QTimer(self)
        self.sway_timer.timeout.connect(self.animate)
        self.sway_timer.start(40)

    def add_slider(self, grid, row, title, low, high, value, unit):
        slider = QSlider(Qt.Horizontal)
        slider.setRange(low, high)
        slider.setValue(value)
        label = QLabel("%d%s" % (value, unit))
        label.setMinimumWidth(44)
        slider.valueChanged.connect(lambda v: label.setText("%d%s" % (v, unit)))
        grid.addWidget(QLabel(title), row, 0)
        grid.addWidget(slider, row, 1)
        grid.addWidget(label, row, 2)
        return slider

    def update_grain(self):
        # 100% density = 10000 dots per 256x256 tile
        self.card.set_grain(self.dot_size.value(), self.density.value() * 100)

    def set_opacity(self, value):
        self.card.grain_opacity = value / 100
        self.card.update()

    def set_card(self, name, value):
        setattr(self.card, name, value)
        self.card.update()

    def sync_light(self):
        for slider, value in ((self.pos_x, self.card.light_x),
                              (self.pos_y, self.card.light_y)):
            slider.setValue(round(value * 100))

    def pick_color(self):
        color = QColorDialog.getColor(self.card.light_color, self, "Light color")
        if color.isValid():
            self.card.light_color = color
            self.show_color()
            self.card.update()

    def show_color(self):
        c = self.card.light_color
        text = "black" if c.lightness() > 128 else "white"
        self.color_button.setStyleSheet("background:%s; color:%s;" % (c.name(), text))

    def canvasChanged(self, canvas):
        pass

    def set_holo(self, value):
        self.card.holo = value
        self.card.update()

    def animate(self):
        if self.sway.isChecked() and self.isVisible() and self.card.last is None:
            self.step += 1
            self.card.tilt(14 * math.sin(self.step / 31), 24 * math.sin(self.step / 23))

    def auto_refresh(self):
        # don't read the document while a stroke is in progress
        if (self.auto.isChecked() and self.isVisible()
                and QApplication.mouseButtons() == Qt.NoButton):
            self.refresh()

    def refresh(self):
        card = self.card
        doc = Krita.instance().activeDocument()
        if doc is None:
            card.base = card.mask = None
            card.message = "No open document"
            card.update()
            return
        w, h = doc.width(), doc.height()
        k = min(1.0, MAX_SIDE / max(w, h))
        sw, sh = max(1, int(w * k)), max(1, int(h * k))

        def shrink(img):
            return img.scaled(sw, sh, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

        base = QImage(sw, sh, QImage.Format_ARGB32_Premultiplied)
        base.fill(Qt.white)
        p = QPainter(base)
        p.drawImage(0, 0, shrink(doc.projection(0, 0, w, h)))
        p.end()

        mask, note = None, ""
        node = doc.nodeByName(LAYER_NAME)
        if node is None:
            note = "Create a layer named Foil and paint on it."
        elif node.colorModel() != "RGBA" or node.colorDepth() != "U8":
            note = "An 8-bit RGB/Alpha document is required."
        else:
            data = bytes(node.projectionPixelData(0, 0, w, h))
            full = QImage(data, w, h, w * 4, QImage.Format_ARGB32)
            mask = shrink(full).convertToFormat(QImage.Format_ARGB32_Premultiplied)

        card.base, card.mask = base, mask
        self.status.setText(note)
        card.update()
