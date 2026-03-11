"""
Десктоп-клиент «Мониторинг конкурентов» (PyQt6).
"""
import json
import sys
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QTextEdit,
    QLineEdit,
    QPushButton,
    QLabel,
    QFileDialog,
    QMessageBox,
    QPlainTextEdit,
    QGroupBox,
)
from PyQt6.QtGui import QPixmap

# Добавляем корень проекта в path для импорта backend при запуске из desktop/
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from desktop.client_api import ClientAPI, DEFAULT_BASE_URL


class Worker(QThread):
    """Поток для вызова API без блокировки UI."""
    result = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            out = self.fn(*self.args, **self.kwargs)
            self.result.emit(out)
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Competitor Monitor — Мониторинг конкурентов")
        self.setMinimumSize(700, 600)
        self.resize(800, 700)
        self.api = ClientAPI(DEFAULT_BASE_URL)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Вкладка: анализ текста
        text_tab = QWidget()
        text_layout = QVBoxLayout(text_tab)
        text_layout.addWidget(QLabel("Текст для анализа (минимум 10 символов):"))
        self.text_input = QPlainTextEdit()
        self.text_input.setPlaceholderText("Вставьте текст конкурента...")
        self.text_input.setMinimumHeight(120)
        text_layout.addWidget(self.text_input)
        self.analyze_text_btn = QPushButton("Проанализировать текст")
        self.analyze_text_btn.clicked.connect(self.on_analyze_text)
        text_layout.addWidget(self.analyze_text_btn)
        text_layout.addWidget(QLabel("Результат:"))
        self.text_result = QPlainTextEdit()
        self.text_result.setReadOnly(True)
        text_layout.addWidget(self.text_result)
        self.tabs.addTab(text_tab, "Анализ текста")

        # Вкладка: анализ изображения
        image_tab = QWidget()
        image_layout = QVBoxLayout(image_tab)
        self.image_path_edit = QLineEdit()
        self.image_path_edit.setPlaceholderText("Путь к файлу изображения")
        image_layout.addWidget(self.image_path_edit)
        row = QHBoxLayout()
        browse_btn = QPushButton("Выбрать файл")
        browse_btn.clicked.connect(self.on_browse_image)
        row.addWidget(browse_btn)
        self.analyze_image_btn = QPushButton("Проанализировать изображение")
        self.analyze_image_btn.clicked.connect(self.on_analyze_image)
        row.addWidget(self.analyze_image_btn)
        image_layout.addLayout(row)
        self.image_preview = QLabel()
        self.image_preview.setMinimumHeight(100)
        self.image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image_layout.addWidget(self.image_preview)
        image_layout.addWidget(QLabel("Результат:"))
        self.image_result = QPlainTextEdit()
        self.image_result.setReadOnly(True)
        image_layout.addWidget(self.image_result)
        self.tabs.addTab(image_tab, "Анализ изображения")

        # Вкладка: парсинг URL
        parse_tab = QWidget()
        parse_layout = QVBoxLayout(parse_tab)
        parse_layout.addWidget(QLabel("URL страницы:"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://example.com")
        parse_layout.addWidget(self.url_input)
        self.parse_btn = QPushButton("Запустить парсинг (HTTP)")
        self.parse_btn.clicked.connect(self.on_parse_demo)
        parse_layout.addWidget(self.parse_btn)
        self.parse_demo_btn = QPushButton("Парсинг конкурентов (Selenium)")
        self.parse_demo_btn.clicked.connect(self.on_parsedemo)
        parse_layout.addWidget(self.parse_demo_btn)
        parse_layout.addWidget(QLabel("Результат:"))
        self.parse_result = QPlainTextEdit()
        self.parse_result.setReadOnly(True)
        parse_layout.addWidget(self.parse_result)
        self.tabs.addTab(parse_tab, "Парсинг")

        # Вкладка: история
        history_tab = QWidget()
        history_layout = QVBoxLayout(history_tab)
        self.history_btn = QPushButton("Загрузить историю")
        self.history_btn.clicked.connect(self.on_load_history)
        history_layout.addWidget(self.history_btn)
        self.history_result = QPlainTextEdit()
        self.history_result.setReadOnly(True)
        history_layout.addWidget(self.history_result)
        self.tabs.addTab(history_tab, "История")

    def _run_worker(self, fn, result_handler, error_handler, *args, **kwargs):
        worker = Worker(fn, *args, **kwargs)
        worker.result.connect(result_handler)
        worker.error.connect(error_handler)
        worker.start()
        return worker

    def on_analyze_text(self):
        text = self.text_input.toPlainText().strip()
        if len(text) < 10:
            QMessageBox.warning(self, "Ошибка", "Введите минимум 10 символов.")
            return
        self.analyze_text_btn.setEnabled(False)
        self._run_worker(
            self.api.analyze_text,
            self._on_analyze_text_done,
            self._on_api_error,
            text,
        )

    def _on_analyze_text_done(self, data):
        self.analyze_text_btn.setEnabled(True)
        if data.get("success") and data.get("analysis"):
            a = data["analysis"]
            lines = []
            if a.get("strengths"):
                lines.append("Сильные стороны:\n" + "\n".join("  • " + s for s in a["strengths"]))
            if a.get("weaknesses"):
                lines.append("Слабые стороны:\n" + "\n".join("  • " + w for w in a["weaknesses"]))
            if a.get("unique_offers"):
                lines.append("Уникальные предложения:\n" + "\n".join("  • " + u for u in a["unique_offers"]))
            if a.get("recommendations"):
                lines.append("Рекомендации:\n" + "\n".join("  • " + r for r in a["recommendations"]))
            if a.get("summary"):
                lines.append("Резюме: " + a["summary"])
            if a.get("tariff_score") is not None:
                lines.append("Оценка тарифов: " + str(a["tariff_score"]) + "/10")
            self.text_result.setPlainText("\n\n".join(lines))
        else:
            self.text_result.setPlainText("Ошибка: " + (data.get("error") or data.get("detail") or json.dumps(data)))

    def on_browse_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выберите изображение", "", "Images (*.png *.jpg *.jpeg *.gif *.webp)")
        if path:
            self.image_path_edit.setText(path)
            pix = QPixmap(path)
            if not pix.isNull():
                self.image_preview.setPixmap(pix.scaled(300, 200, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            else:
                self.image_preview.clear()

    def on_analyze_image(self):
        path = self.image_path_edit.text().strip()
        if not path or not Path(path).exists():
            QMessageBox.warning(self, "Ошибка", "Выберите существующий файл изображения.")
            return
        self.analyze_image_btn.setEnabled(False)
        self._run_worker(
            self.api.analyze_image,
            self._on_analyze_image_done,
            self._on_api_error,
            path,
        )

    def _on_analyze_image_done(self, data):
        self.analyze_image_btn.setEnabled(True)
        if data.get("success") and data.get("analysis"):
            a = data["analysis"]
            lines = []
            if a.get("description"):
                lines.append("Описание: " + a["description"])
            if a.get("marketing_insights"):
                lines.append("Инсайты:\n" + "\n".join("  • " + i for i in a["marketing_insights"]))
            if a.get("visual_style_analysis"):
                lines.append("Визуальный стиль: " + a["visual_style_analysis"])
            if a.get("recommendations"):
                lines.append("Рекомендации:\n" + "\n".join("  • " + r for r in a["recommendations"]))
            scores = []
            if a.get("visual_style_score") is not None:
                scores.append("визуальный стиль " + str(a["visual_style_score"]) + "/10")
            if a.get("design_score") is not None:
                scores.append("дизайн " + str(a["design_score"]) + "/10")
            if a.get("tariff_score") is not None:
                scores.append("тариф " + str(a["tariff_score"]) + "/10")
            if scores:
                lines.append("Оценки: " + ", ".join(scores))
            self.image_result.setPlainText("\n\n".join(lines))
        else:
            self.image_result.setPlainText("Ошибка: " + (data.get("error") or data.get("detail") or json.dumps(data)))

    def on_parse_demo(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Ошибка", "Введите URL.")
            return
        if not url.startswith("http"):
            url = "https://" + url
        self.parse_btn.setEnabled(False)
        self._run_worker(
            self.api.parse_demo,
            self._on_parse_demo_done,
            self._on_api_error,
            url,
        )

    def _on_parse_demo_done(self, data):
        self.parse_btn.setEnabled(True)
        if data.get("success") and data.get("data"):
            d = data["data"]
            lines = ["URL: " + d.get("url", ""), "Title: " + (d.get("title") or ""), "H1: " + (d.get("h1") or "")]
            if d.get("first_paragraph"):
                lines.append("Первый абзац: " + (d["first_paragraph"][:300] or "") + "...")
            if d.get("analysis"):
                a = d["analysis"]
                lines.append("Резюме: " + (a.get("summary") or ""))
            if d.get("error"):
                lines.append("Ошибка: " + d["error"])
            self.parse_result.setPlainText("\n".join(lines))
        else:
            self.parse_result.setPlainText("Ошибка: " + (data.get("error") or data.get("detail") or json.dumps(data)))

    def on_parsedemo(self):
        self.parse_demo_btn.setEnabled(False)
        self._run_worker(
            self.api.parsedemo,
            self._on_parsedemo_done,
            self._on_api_error,
        )

    def _on_parsedemo_done(self, data):
        self.parse_demo_btn.setEnabled(True)
        if data.get("success") and data.get("items"):
            lines = []
            for item in data["items"]:
                lines.append("URL: " + item.get("url", ""))
                lines.append("  Title: " + (item.get("title") or "-"))
                lines.append("  H1: " + (item.get("h1") or "-"))
                if item.get("error"):
                    lines.append("  Ошибка: " + item["error"])
                lines.append("")
            self.parse_result.setPlainText("\n".join(lines))
        else:
            self.parse_result.setPlainText(json.dumps(data, ensure_ascii=False, indent=2))

    def on_load_history(self):
        self.history_btn.setEnabled(False)
        self._run_worker(
            self.api.history,
            self._on_history_done,
            self._on_api_error,
        )

    def _on_history_done(self, data):
        self.history_btn.setEnabled(True)
        items = data.get("items") or []
        if not items:
            self.history_result.setPlainText("История пуста.")
        else:
            lines = []
            for it in items:
                lines.append(f"[{it.get('request_type')}] {it.get('timestamp', '')}")
                lines.append("  Запрос: " + (it.get("request_summary") or "")[:100])
                lines.append("  Ответ: " + (it.get("response_summary") or "")[:100])
                lines.append("")
            self.history_result.setPlainText("\n".join(lines))

    def _on_api_error(self, msg):
        QMessageBox.critical(self, "Ошибка API", msg)
        for btn in (self.analyze_text_btn, self.analyze_image_btn, self.parse_btn, self.parse_demo_btn, self.history_btn):
            if hasattr(btn, "setEnabled"):
                btn.setEnabled(True)


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
