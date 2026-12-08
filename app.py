"""Mostruário portátil de fontes para o Windows."""

import hashlib
import json
import os
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import (
    QAbstractListModel, QIODevice, QModelIndex, QRectF, QSaveFile, QSize, Qt, QTimer, Signal,
)
from PySide6.QtGui import (
    QActionGroup, QColor, QFont, QFontDatabase, QFontMetricsF, QPainter, QPen, QRawFont,
)
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame,
    QHBoxLayout, QLabel, QLineEdit, QListView, QMainWindow, QMenu, QMessageBox,
    QPushButton, QStackedWidget, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget,
)


SUPPORTED = {".ttf", ".otf"}
SAMPLE = "João Pedro"
DEFAULT_SIZE = 36
CARD_HEIGHT = 108
AUTO_CARD_WIDTH = 220
CARD_GAP = 8

STYLES = """
QMainWindow, QDialog, QFrame#toolbar { background: #f5f7fa; }
QFrame#toolbar { border-bottom: 1px solid #d9e0e9; }
QLineEdit, QComboBox, QPushButton {
    background: #ffffff; color: #172234; border: 1px solid #bdc8d8;
    border-radius: 6px; padding: 6px 10px; min-height: 22px;
}
QLineEdit:focus, QComboBox:focus, QPushButton:focus { border-color: #1762d4; }
QPushButton:hover { background: #eff5ff; }
QPushButton:checked { background: #e5efff; border-color: #1762d4; color: #164c99; }
QPushButton:disabled { color: #64748b; background: #eef1f5; }
QListView { background: #f5f7fa; border: none; }
QLabel#hint { color: #46556a; }
"""


def app_directory():
    executable = sys.executable if getattr(sys, "frozen", False) else __file__
    return Path(executable).resolve().parent


def default_settings():
    return {"columns": 4, "size": DEFAULT_SIZE, "order": "az", "favorites": []}


def read_settings(path):
    settings = default_settings()
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return settings, ""
    except (OSError, ValueError) as error:
        return settings, f"Não foi possível ler as preferências. {error}"

    if not isinstance(stored, dict):
        return settings, "O arquivo de preferências está em um formato inválido."
    if type(stored.get("columns")) is int and stored["columns"] in (0, 2, 3, 4, 5, 6):
        settings["columns"] = stored["columns"]
    if type(stored.get("size")) is int and 16 <= stored["size"] <= 72:
        settings["size"] = stored["size"]
    if stored.get("order") in ("az", "favorites"):
        settings["order"] = stored["order"]
    if isinstance(stored.get("favorites"), list):
        settings["favorites"] = [item for item in stored["favorites"] if isinstance(item, str)]
    return settings, ""


def write_atomically(path, data):
    file = QSaveFile(str(path))
    if not file.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError(file.errorString())
    if file.write(data) != len(data):
        file.cancelWriting()
        raise OSError(file.errorString())
    if not file.commit():
        raise OSError(file.errorString())


def font_files(directory):
    def report_error(error):
        raise error

    for root, directories, files in os.walk(directory, onerror=report_error):
        directories.sort(key=str.casefold)
        for name in sorted(files, key=str.casefold):
            path = Path(root) / name
            if path.suffix.lower() in SUPPORTED:
                yield path


@dataclass
class FontFace:
    key: str
    name: str
    filename: str
    font: QFont
    raw: QRawFont

    def missing_characters(self, text):
        characters = dict.fromkeys(unicodedata.normalize("NFC", text))
        return [char for char in characters if not char.isspace()
                and unicodedata.category(char) != "Cf"
                and not self.raw.supportsCharacter(ord(char))]


class FontLibrary:
    def __init__(self, directory):
        self.directory = directory
        self.faces = {}

    def add(self, path, *, copy_to_library):
        suffix = path.suffix.lower()
        if suffix not in SUPPORTED:
            raise ValueError("formato incompatível. Use arquivos .ttf ou .otf.")
        data = path.read_bytes()
        key = hashlib.sha256(data).hexdigest()
        if key in self.faces:
            return False

        raw = QRawFont(data, 36)
        if not raw.isValid():
            raise ValueError("arquivo inválido ou fonte incompatível.")
        font_id = QFontDatabase.addApplicationFontFromData(data)
        if font_id < 0:
            raise ValueError("não foi possível carregar a fonte.")

        families = QFontDatabase.applicationFontFamilies(font_id)
        if not families:
            QFontDatabase.removeApplicationFont(font_id)
            raise ValueError("a fonte não tem uma família identificável.")

        family = raw.familyName() if raw.familyName() in families else families[0]
        style = raw.styleName()
        font = QFontDatabase.font(family, style, 12)
        font.setStyleStrategy(QFont.StyleStrategy.NoFontMerging)
        name = family
        if style and style.casefold() not in {"regular", "normal", "book", "roman"}:
            name = f"{family} · {style}"

        if copy_to_library:
            try:
                self.directory.mkdir(exist_ok=True)
                safe_stem = path.stem[:64].rstrip(". ") or "fonte"
                destination = self.directory / f"{safe_stem}-{key[:16]}{suffix}"
                write_atomically(destination, data)
            except OSError:
                QFontDatabase.removeApplicationFont(font_id)
                raise

        filename = path.name
        if not copy_to_library and path.stem.endswith(f"-{key[:16]}"):
            filename = path.stem[:-17] + path.suffix
        self.faces[key] = FontFace(key, name, filename, font, raw)
        return True


def draw_preview(painter, rect, text, font, maximum_size):
    fitted = QFont(font)
    text = unicodedata.normalize("NFC", text)
    if not text or rect.isEmpty():
        return

    def measure(size):
        fitted.setPixelSize(size)
        metrics = QFontMetricsF(fitted, painter.device())
        return metrics.tightBoundingRect(text)

    bounds = measure(maximum_size)
    if bounds.width() > rect.width() or bounds.height() > rect.height():
        low, high = 1, maximum_size - 1
        while low <= high:
            size = (low + high) // 2
            bounds = measure(size)
            if bounds.width() <= rect.width() and bounds.height() <= rect.height():
                low = size + 1
            else:
                high = size - 1
        bounds = measure(max(1, high))

    painter.save()
    painter.setClipRect(rect)
    painter.setFont(fitted)
    painter.setPen(QColor("#172234"))
    painter.drawText(QRectF(rect).center() - bounds.center(), text)
    painter.restore()


class FontModel(QAbstractListModel):
    def __init__(self, parent):
        super().__init__(parent)
        self.faces = []

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.faces)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        face = self.faces[index.row()]
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.AccessibleTextRole):
            return face.name
        if role == Qt.ItemDataRole.ToolTipRole:
            return f"{face.name}\n{face.filename}"
        if role == Qt.ItemDataRole.UserRole:
            return face
        return None

    def set_faces(self, faces):
        self.beginResetModel()
        self.faces = faces
        self.endResetModel()


class FontCards(QStyledItemDelegate):
    def __init__(self, window):
        super().__init__(window)
        self.window = window

    def sizeHint(self, option, index):
        return self.window.grid.gridSize()

    @staticmethod
    def star_rect(rect):
        star = rect.adjusted(0, 0, -CARD_GAP - 3, -6)
        star.setLeft(star.right() - 29)
        star.setTop(star.bottom() - 28)
        return star

    def paint(self, painter, option, index):
        face = index.data(Qt.ItemDataRole.UserRole)
        rect = option.rect.adjusted(0, 0, -CARD_GAP, -CARD_GAP)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        focused = bool(option.state & QStyle.StateFlag.State_HasFocus)

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#1762d4" if selected or focused else "#d1dae6")))
        painter.setBrush(QColor("#edf4ff" if selected else "#f9fbff" if hovered else "#ffffff"))
        painter.drawRoundedRect(rect.adjusted(0, 0, -1, -1), 8, 8)

        text = self.window.preview_text()
        missing = face.missing_characters(text)
        preview = rect.adjusted(12, 10, -12, -34 if not missing else -46)
        draw_preview(painter, preview, text, face.font, self.window.size_value)

        painter.setFont(option.font)
        painter.setPen(QColor("#42536a"))
        label = rect.adjusted(11, rect.height() - 31, -35, -5)
        name = QFontMetricsF(option.font).elidedText(face.name, Qt.TextElideMode.ElideRight, label.width())
        painter.drawText(label, Qt.AlignmentFlag.AlignVCenter, name)
        if missing:
            warning = rect.adjusted(11, rect.height() - 48, -10, -29)
            painter.setPen(QColor("#92400e"))
            message = "Falta: " + " ".join(missing)
            message = QFontMetricsF(option.font).elidedText(
                message, Qt.TextElideMode.ElideRight, warning.width()
            )
            painter.drawText(warning, Qt.AlignmentFlag.AlignVCenter, message)

        favorite = face.key in self.window.favorites
        star_font = QFont(option.font)
        star_font.setPixelSize(19)
        painter.setFont(star_font)
        painter.setPen(QColor("#1762d4" if favorite else "#52647c"))
        painter.drawText(self.star_rect(option.rect), Qt.AlignmentFlag.AlignCenter,
                         "★" if favorite else "☆")
        painter.restore()


class FontGrid(QListView):
    favorite_clicked = Signal(str)
    preview_requested = Signal(QModelIndex)

    def __init__(self):
        super().__init__()
        self.columns = 4
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setMovement(QListView.Movement.Static)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setUniformItemSizes(True)
        self.setMouseTracking(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.setWrapping(True)

    def update_grid_size(self):
        # Leave a pixel at the edge because QListView wraps at the right boundary.
        width = self.viewport().width() - 1
        columns = self.columns or max(2, min(6, width // AUTO_CARD_WIDTH))
        self.setGridSize(QSize(max(1, width // columns), CARD_HEIGHT))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_grid_size()

    def star_index(self, event):
        point = event.position().toPoint()
        index = self.indexAt(point)
        if (event.button() == Qt.MouseButton.LeftButton and index.isValid()
                and FontCards.star_rect(self.visualRect(index)).contains(point)):
            return index
        return QModelIndex()

    def mouseReleaseEvent(self, event):
        index = self.star_index(event)
        if index.isValid():
            self.favorite_clicked.emit(index.data(Qt.ItemDataRole.UserRole).key)
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if not self.star_index(event).isValid():
            super().mouseDoubleClickEvent(event)

    def keyPressEvent(self, event):
        index = self.currentIndex()
        if index.isValid():
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.preview_requested.emit(index)
                return
            if event.key() == Qt.Key.Key_Space:
                self.favorite_clicked.emit(index.data(Qt.ItemDataRole.UserRole).key)
                return
        super().keyPressEvent(event)


class LargePreview(QWidget):
    def __init__(self, face, text):
        super().__init__()
        self.face = face
        self.text = text
        self.setMinimumHeight(160)
        self.setAccessibleName(text)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#ffffff"))
        draw_preview(painter, self.rect().adjusted(16, 12, -16, -12), self.text,
                     self.face.font, min(160, self.height() - 24))


class MainWindow(QMainWindow):
    def __init__(self, directory):
        super().__init__()
        self.setWindowTitle("Mostrar Fontes")
        self.resize(1040, 650)
        self.setMinimumWidth(660)
        self.config_path = directory / "config.json"
        self.settings, settings_error = read_settings(self.config_path)
        self.favorites = set(self.settings["favorites"])
        self.size_value = self.settings["size"]
        self.library = FontLibrary(directory / "Fontes")

        self.input = QLineEdit()
        self.input.setPlaceholderText("Nome para gravação")
        self.input.setAccessibleName("Nome para gravação")
        self.input.setClearButtonEnabled(True)
        self.input.textChanged.connect(self.text_changed)
        self.favorites_button = QPushButton("★  Favoritas")
        self.favorites_button.setCheckable(True)
        self.favorites_button.toggled.connect(self.refresh_grid)
        self.copy_button = QPushButton("Copiar nome")
        self.copy_button.setEnabled(False)
        self.copy_button.clicked.connect(self.copy_name)

        self.size_control = QComboBox()
        self.size_control.setAccessibleName("Tamanho da prévia")
        for size in sorted({16, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72, self.size_value}):
            self.size_control.addItem(str(size), size)
        self.size_control.setCurrentIndex(self.size_control.findData(self.size_value))
        self.size_control.currentIndexChanged.connect(self.change_size)

        self.grid = FontGrid()
        self.grid.columns = self.settings["columns"]
        self.grid.setAccessibleName("Grade de fontes")
        self.model = FontModel(self.grid)
        self.grid.setModel(self.model)
        self.grid.setItemDelegate(FontCards(self))
        self.grid.doubleClicked.connect(self.open_preview)
        self.grid.preview_requested.connect(self.open_preview)
        self.grid.favorite_clicked.connect(self.toggle_favorite)

        self.hint = QLabel()
        self.hint.setObjectName("hint")
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.hint)
        self.stack.addWidget(self.grid)

        toolbar = QFrame()
        toolbar.setObjectName("toolbar")
        controls = QHBoxLayout(toolbar)
        controls.setContentsMargins(14, 10, 14, 10)
        controls.addWidget(self.input, 1)
        controls.addWidget(self.favorites_button)
        controls.addWidget(QLabel("Tamanho"))
        controls.addWidget(self.size_control)
        controls.addWidget(self.exhibition_menu())
        controls.addWidget(self.font_menu())
        controls.addWidget(self.copy_button)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(toolbar)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.stack.setContentsMargins(14, 8, 6, 0)
        self.statusBar().setSizeGripEnabled(False)
        self.refresh_grid()
        self.input.setFocus()
        QTimer.singleShot(0, lambda: self.load_saved_fonts(settings_error))

    def exhibition_menu(self):
        button = QPushButton("Exibição")
        menu = QMenu(button)
        columns = menu.addMenu("Colunas")
        column_group = QActionGroup(columns)
        for number, label in [(0, "Automático"), *[(n, str(n)) for n in range(2, 7)]]:
            action = columns.addAction(label)
            action.setCheckable(True)
            action.setChecked(number == self.settings["columns"])
            column_group.addAction(action)
            action.triggered.connect(lambda checked=False, n=number: self.change_columns(n))
        order = menu.addMenu("Ordenação")
        order_group = QActionGroup(order)
        for key, label in (("az", "A–Z"), ("favorites", "Favoritas primeiro")):
            action = order.addAction(label)
            action.setCheckable(True)
            action.setChecked(key == self.settings["order"])
            order_group.addAction(action)
            action.triggered.connect(lambda checked=False, value=key: self.change_order(value))
        button.setMenu(menu)
        return button

    def font_menu(self):
        button = QPushButton("Fontes")
        menu = QMenu(button)
        menu.addAction("Adicionar arquivos…", self.choose_files)
        menu.addAction("Importar pasta…", self.choose_folder)
        button.setMenu(menu)
        return button

    def preview_text(self):
        return self.input.text() if self.input.text().strip() else SAMPLE

    def text_changed(self, text):
        self.copy_button.setEnabled(bool(text.strip()))
        self.grid.viewport().update()

    def copy_name(self):
        text = self.input.text()
        if text.strip():
            QApplication.clipboard().setText(text)
            self.statusBar().showMessage("Nome copiado.", 3500)

    def save_preferences(self):
        self.settings["favorites"] = sorted(self.favorites)
        data = json.dumps(self.settings, indent=2, ensure_ascii=False).encode("utf-8")
        try:
            write_atomically(self.config_path, data)
        except OSError as error:
            self.statusBar().showMessage(f"Não foi possível salvar as preferências. {error}")

    def change_size(self):
        self.size_value = self.size_control.currentData()
        self.settings["size"] = self.size_value
        self.grid.viewport().update()
        self.save_preferences()

    def change_columns(self, number):
        self.settings["columns"] = number
        self.grid.columns = number
        self.grid.update_grid_size()
        self.save_preferences()

    def change_order(self, value):
        self.settings["order"] = value
        self.refresh_grid()
        self.save_preferences()

    def toggle_favorite(self, key):
        if key in self.favorites:
            self.favorites.remove(key)
        else:
            self.favorites.add(key)
        if self.favorites_button.isChecked() or self.settings["order"] == "favorites":
            self.refresh_grid()
        else:
            self.grid.viewport().update()
        self.save_preferences()

    def refresh_grid(self):
        faces = self.library.faces.values()
        filtered = self.favorites_button.isChecked()
        if filtered:
            faces = [face for face in faces if face.key in self.favorites]
        favorites_first = self.settings["order"] == "favorites"
        faces = sorted(faces, key=lambda face: (
            favorites_first and face.key not in self.favorites,
            face.name.casefold(), face.filename.casefold(),
        ))
        scrollbar = self.grid.verticalScrollBar()
        position = scrollbar.value()
        self.model.set_faces(faces)
        if faces:
            self.stack.setCurrentWidget(self.grid)
            self.grid.update_grid_size()
            self.grid.doItemsLayout()
            scrollbar.setValue(position)
        else:
            self.hint.setText("Nenhuma fonte favorita." if filtered else
                              "Use o menu Fontes para adicionar arquivos .ttf ou .otf.")
            self.stack.setCurrentWidget(self.hint)
        count = len(faces)
        self.statusBar().showMessage(f"{count} {'fonte' if count == 1 else 'fontes'}")

    def load_saved_fonts(self, settings_error):
        if self.library.directory.is_dir():
            self.load_fonts(font_files(self.library.directory), importing=False)
        if settings_error:
            self.statusBar().showMessage(settings_error)

    def choose_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Adicionar arquivos de fontes", "",
            "Fontes (*.ttf *.otf *.TTF *.OTF);;Todos os arquivos (*)",
        )
        if paths:
            self.load_fonts((Path(path) for path in paths), importing=True)

    def choose_folder(self):
        directory = QFileDialog.getExistingDirectory(self, "Importar pasta de fontes")
        if directory:
            self.load_fonts(font_files(Path(directory)), importing=True)

    def load_fonts(self, paths, *, importing):
        errors = []
        added = duplicates = 0
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for path in paths:
                try:
                    if self.library.add(path, copy_to_library=importing):
                        added += 1
                    else:
                        duplicates += 1
                except (OSError, ValueError) as error:
                    errors.append(f"{path.name} — {error}")
        except OSError as error:
            errors.append(str(error))
        finally:
            QApplication.restoreOverrideCursor()

        if importing and added and self.favorites_button.isChecked():
            self.favorites_button.setChecked(False)
        else:
            self.refresh_grid()
        if importing:
            message = (f"{added} adicionadas · {duplicates} já estavam na coleção"
                       if added or duplicates or errors else "Nenhum arquivo .ttf ou .otf encontrado.")
            self.statusBar().showMessage(message, 7000)
        if errors:
            alert = QMessageBox(self)
            alert.setIcon(QMessageBox.Icon.Warning)
            alert.setWindowTitle("Fontes")
            alert.setText(f"{len(errors)} {'falha' if len(errors) == 1 else 'falhas'} ao carregar fontes.")
            alert.setDetailedText("\n".join(errors))
            alert.exec()

    def open_preview(self, index):
        face = index.data(Qt.ItemDataRole.UserRole)
        if face is None:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Prévia · {face.name}")
        dialog.resize(min(self.width(), 900), 300)
        layout = QVBoxLayout(dialog)
        text = self.preview_text()
        layout.addWidget(LargePreview(face, text), 1)
        details = QLabel(f"{face.name}  ·  {face.filename}")
        details.setTextFormat(Qt.TextFormat.PlainText)
        details.setWordWrap(True)
        details.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(details)
        missing = face.missing_characters(text)
        if missing:
            warning = QLabel("Caracteres ausentes: " + " ".join(missing))
            warning.setTextFormat(Qt.TextFormat.PlainText)
            warning.setWordWrap(True)
            warning.setStyleSheet("color: #92400e")
            layout.addWidget(warning)
        buttons = QDialogButtonBox()
        copy = buttons.addButton("Copiar nome", QDialogButtonBox.ButtonRole.ActionRole)
        copy.setEnabled(bool(self.input.text().strip()))
        copy.clicked.connect(self.copy_name)
        buttons.addButton("Fechar", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Mostrar Fontes")
    app.setStyleSheet(STYLES)
    window = MainWindow(app_directory())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
