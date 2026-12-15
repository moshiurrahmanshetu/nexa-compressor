"""Image preview and before/after comparison widgets (Qt).

Thumbnails are produced by Pillow at a capped resolution so full-size
images never reach the GUI. All widgets are theme-agnostic.
"""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

PREVIEW_MAX_DIM = 1600  # px — thumbnails never exceed this


def load_preview_pixmap(path: str | os.PathLike, max_dim: int = PREVIEW_MAX_DIM):
    """Decode ``path`` via Pillow, thumbnail, return (QPixmap, info dict).

    ``info``: width, height, mode, has_alpha, size_bytes, format.
    Raises on missing/corrupt files — callers handle gracefully.
    """
    from PIL import Image

    p = Path(path)
    with Image.open(p) as im:
        im.load()
        width, height = im.size
        mode, has_alpha = im.mode, ("A" in im.getbands() or im.mode == "P" and "transparency" in im.info)
        fmt = im.format or p.suffix.lstrip(".").upper()
        im.thumbnail((max_dim, max_dim), Image.LANCZOS)
        rgba = im.convert("RGBA") if has_alpha else im.convert("RGB")
        qimg = QImage(
            rgba.tobytes(), rgba.width, rgba.height,
            rgba.width * 4 if has_alpha else rgba.width * 3,
            QImage.Format.Format_RGBA8888 if has_alpha else QImage.Format.Format_RGB888,
        ).copy()
    return QPixmap.fromImage(qimg), {
        "width": width, "height": height, "mode": mode,
        "has_alpha": has_alpha, "size_bytes": p.stat().st_size,
        "format": fmt, "name": p.name,
    }


class PreviewLoaderSignals(QObject):
    ready = Signal(object, object, object)  # path, pixmap|None, info|error-str


class PreviewLoader(QRunnable):
    """Loads one preview off the GUI thread."""

    def __init__(self, path, max_dim: int = PREVIEW_MAX_DIM):
        super().__init__()
        self._path = Path(path)
        self._max_dim = max_dim
        self.signals = PreviewLoaderSignals()
        self.setAutoDelete(True)

    def run(self):
        try:
            pixmap, info = load_preview_pixmap(self._path, self._max_dim)
            self.signals.ready.emit(str(self._path), pixmap, info)
        except Exception as exc:  # noqa: BLE001
            self.signals.ready.emit(str(self._path), None, str(exc))


class ZoomableGraphicsView(QGraphicsView):
    """QGraphicsView with wheel zoom and drag-pan."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._zoom = 1.0
        self.setRenderHints(
            __import__("PySide6.QtGui", fromlist=["QPainter"]).QPainter.RenderHint.SmoothPixmapTransform
            | __import__("PySide6.QtGui", fromlist=["QPainter"]).QPainter.RenderHint.Antialiasing
        )
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self._zoom = max(0.05, min(20.0, self._zoom * factor))
        self.scale(factor, factor)

    def fit_to_view(self):
        self.fitInView(self.scene().sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)
        self._zoom = 1.0

    def reset_zoom(self):
        self.resetTransform()
        self._zoom = 1.0
        self.fit_to_view()


class ImagePreviewWidget(QFrame):
    """Labeled, zoomable preview of one image file."""

    def __init__(self, title: str = "Preview", parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)

        self.view = ZoomableGraphicsView()
        self.view.setMinimumHeight(220)
        self.scene = QGraphicsScene(self.view)
        self.view.setScene(self.scene)
        self._item = None
        self._pixmap = None

        top = QHBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setObjectName("cardTitle")
        top.addWidget(self.title_label)
        top.addStretch(1)
        for text, tip, fn in (
            ("−", "Zoom out", lambda: self._zoom_by(1 / 1.25)),
            ("+", "Zoom in", lambda: self._zoom_by(1.25)),
            ("Fit", "Fit to window", self.view.fit_to_view),
            ("100%", "Actual size", self.view.reset_zoom),
        ):
            btn = QPushButton(text)
            btn.setObjectName("ghostButton")
            btn.setToolTip(tip)
            btn.setFixedWidth(44)
            btn.clicked.connect(fn)
            top.addWidget(btn)
        layout.addLayout(top)
        layout.addWidget(self.view, stretch=1)

        self.info_label = QLabel("No image loaded")
        self.info_label.setObjectName("muted")
        layout.addWidget(self.info_label)

    def _zoom_by(self, factor):
        self.view._zoom = max(0.05, min(20.0, self.view._zoom * factor))
        self.view.scale(factor, factor)

    def set_title(self, text: str) -> None:
        self.title_label.setText(text)

    def load(self, path: str | os.PathLike, worker_pool=None) -> None:
        """Load asynchronously via QThreadPool (or synchronously if None)."""
        self._path = Path(path)
        self.info_label.setText(f"Loading {self._path.name}…")
        loader = PreviewLoader(self._path)
        loader.signals.ready.connect(self._on_loaded)
        (worker_pool or QThreadPool.globalInstance()).start(loader)

    def _on_loaded(self, path_str: str, pixmap, info) -> None:
        if str(getattr(self, "_path", "")) != path_str:
            return  # stale result
        if pixmap is None:
            self._clear()
            self.info_label.setText(f"Could not load image: {info}")
            return
        self._pixmap = pixmap
        if self._item is None:
            self._item = QGraphicsPixmapItem(pixmap)
            self.scene.addItem(self._item)
        else:
            self._item.setPixmap(pixmap)
        self.scene.setSceneRect(self._item.boundingRect())
        self.view.fit_to_view()
        if isinstance(info, dict):
            self.info_label.setText(
                f"{info['width']}×{info['height']}  {info['format']}  "
                f"{info['mode']}  {info['size_bytes'] / 1024:.1f} KB"
                + ("  α" if info.get("has_alpha") else "")
            )

    def _clear(self):
        if self._item is not None:
            self.scene.removeItem(self._item)
            self._item = None
        self._pixmap = None


class ComparisonView(QWidget):
    """Side-by-side original vs compressed preview."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.original = ImagePreviewWidget("Original")
        self.compressed = ImagePreviewWidget("Compressed")
        layout.addWidget(self.original, stretch=1)
        layout.addWidget(self.compressed, stretch=1)

    def load_pair(self, original_path, compressed_path, pool=None) -> None:
        self.original.set_title(f"Original — {Path(original_path).name}")
        self.compressed.set_title(f"Compressed — {Path(compressed_path).name}")
        self.original.load(original_path, pool)
        self.compressed.load(compressed_path, pool)

    def clear(self) -> None:
        self.original._clear()
        self.compressed._clear()
        self.original.info_label.setText("No image loaded")
        self.compressed.info_label.setText("No image loaded")


class ImageInfoPanel(QFrame):
    """Metadata + savings panel for a CompressionResult."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        self._label = QLabel("Select a completed job to inspect it.")
        self._label.setObjectName("muted")
        self._label.setWordWrap(True)
        layout.addWidget(self._label)

    def show_result(self, job) -> None:
        """``job`` is a FileJob with a CompressionResult (or None)."""
        from app.utils.formatting import human_readable_size

        r = getattr(job, "result", None)
        if r is None or not r.success:
            self._label.setText(
                getattr(job, "message", "") or "No result available."
            )
            return
        lines = [
            f"<b>{job.name}</b>",
            f"Original: {human_readable_size(r.original_size)}  "
            f"({r.width}×{r.height} before)  →  "
            f"Output: {human_readable_size(r.output_size)}",
            f"Saved: {human_readable_size(max(r.bytes_saved, 0))} "
            f"({r.percent_saved:.1f}%)",
        ]
        if r.target_size_bytes:
            lines.append(
                f"Target: {human_readable_size(r.target_size_bytes)}  "
                f"Quality: {r.final_quality or 'n/a'}  "
                f"Attempts: {r.attempts}  "
                f"Status: {'Achieved' if r.target_achieved else 'Best Possible'}"
            )
        lines.append(f"Time: {r.duration_seconds * 1000:.0f} ms")
        if r.explanation:
            lines.append(r.explanation)
        self._label.setText("<br>".join(lines))


class PreviewDialog(QDialog):
    """Modal before/after preview for one completed job."""

    def __init__(self, job, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Preview — {job.name}")
        self.setMinimumSize(900, 600)
        layout = QVBoxLayout(self)

        self.comparison = ComparisonView()
        layout.addWidget(self.comparison, stretch=1)

        self.info = ImageInfoPanel()
        layout.addWidget(self.info)

        r = job.result
        if r and r.success and r.output_path and Path(r.output_path).is_file():
            self.comparison.load_pair(job.path, r.output_path)
        else:
            self.comparison.original.load(job.path)
            self.comparison.compressed.info_label.setText(
                "Output file missing."
            )
        self.info.show_result(job)
