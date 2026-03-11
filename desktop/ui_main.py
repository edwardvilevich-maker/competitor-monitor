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
        # Храним активные воркеры, чтобы их не уничтожали сборщиком мусора
        self._workers: list[Worker] = []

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
        """Запустить Worker в отдельном потоке и сохранить ссылку."""
        worker = Worker(fn, *args, **kwargs)
        self._workers.append(worker)
        worker.result.connect(result_handler)
        worker.error.connect(error_handler)

        def _on_finished():
            try:
                if worker in self._workers:
                    self._workers.remove(worker)
            except Exception:
                pass

        worker.finished.connect(_on_finished)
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
        try:
            self._render_analyze_text_result(data)
        except Exception as e:
            self.text_result.setPlainText("Ошибка при выводе: " + str(e))

    def _render_analyze_text_result(self, data):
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
            err = data.get("error") or data.get("detail")
            if isinstance(err, list) and err and isinstance(err[0], dict):
                err = err[0].get("msg", str(err))
            self.text_result.setPlainText("Ошибка: " + str(err or json.dumps(data)))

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
        try:
            self._render_analyze_image_result(data)
        except Exception as e:
            self.image_result.setPlainText("Ошибка при выводе: " + str(e))

    def _render_analyze_image_result(self, data):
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
            err = data.get("error") or data.get("detail")
            if isinstance(err, list) and err and isinstance(err[0], dict):
                err = err[0].get("msg", str(err))
            self.image_result.setPlainText("Ошибка: " + str(err or json.dumps(data)))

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
        try:
            if not isinstance(data, dict):
                self.parse_result.setPlainText("Ошибка: неверный ответ сервера.")
                return
            if data.get("success") and data.get("data"):
                d = data["data"]
                if not isinstance(d, dict):
                    d = {}
                lines = [
                    "URL: " + str(d.get("url", "")),
                    "Title: " + str(d.get("title") or ""),
                    "H1: " + str(d.get("h1") or ""),
                ]
                fp = d.get("first_paragraph")
                if fp and isinstance(fp, str):
                    lines.append("Первый абзац: " + (fp[:300] if len(fp) > 300 else fp) + ("..." if len(fp) > 300 else ""))
                if d.get("analysis") and isinstance(d["analysis"], dict):
                    a = d["analysis"]
                    lines.append("Резюме: " + str(a.get("summary") or ""))
                if d.get("error"):
                    lines.append("Ошибка: " + str(d["error"]))
                self.parse_result.setPlainText("\n".join(lines))
            else:
                err = data.get("error") or data.get("detail")
                if isinstance(err, list) and err:
                    err = err[0].get("msg", str(err[0])) if isinstance(err[0], dict) else str(err)
                elif err is None:
                    err = json.dumps(data, ensure_ascii=False)
                self.parse_result.setPlainText("Ошибка: " + str(err))
        except Exception as e:
            self.parse_result.setPlainText("Ошибка при выводе результата: " + str(e))

    def on_parsedemo(self):
        self.parse_demo_btn.setEnabled(False)
        self._run_worker(
            self.api.parsedemo,
            self._on_parsedemo_done,
            self._on_api_error,
        )

    def _on_parsedemo_done(self, data):
        self.parse_demo_btn.setEnabled(True)
        try:
            if not isinstance(data, dict):
                self.parse_result.setPlainText(str(data))
                return
            if not data.get("success"):
                self.parse_result.setPlainText(json.dumps(data, ensure_ascii=False, indent=2))
                return
            lines = []
            if data.get("comparative_analysis"):
                lines.append("=== СРАВНИТЕЛЬНЫЙ АНАЛИЗ КОНКУРЕНТОВ ===")
                lines.append("")
                lines.append(data.get("comparative_analysis", ""))
                lines.append("")
                lines.append("--- Данные по сайтам ---")
                lines.append("")
            for item in data.get("items") or []:
                lines.append("URL: " + item.get("url", ""))
                lines.append("  Title: " + (item.get("title") or "-"))
                lines.append("  H1: " + (item.get("h1") or "-"))
                if item.get("error"):
                    lines.append("  Ошибка: " + str(item["error"]))
                lines.append("")
            self.parse_result.setPlainText("\n".join(lines) if lines else "Нет данных.")
        except Exception as e:
            self.parse_result.setPlainText("Ошибка при выводе: " + str(e))

    def on_load_history(self):
        self.history_btn.setEnabled(False)
        self._run_worker(
            self.api.history,
            self._on_history_done,
            self._on_api_error,
        )

    def _on_history_done(self, data):
        self.history_btn.setEnabled(True)
        try:
            items = data.get("items", []) if isinstance(data, dict) else []
            if not items:
                self.history_result.setPlainText("История пуста.")
            else:
                lines = []
                for it in items:
                    if not isinstance(it, dict):
                        continue
                    lines.append(f"[{it.get('request_type', '')}] {it.get('timestamp', '')}")
                    lines.append("  Запрос: " + (str(it.get("request_summary") or "")[:100]))
                    lines.append("  Ответ: " + (str(it.get("response_summary") or "")[:100]))
                    lines.append("")
                self.history_result.setPlainText("\n".join(lines))
        except Exception as e:
            self.history_result.setPlainText("Ошибка при выводе: " + str(e))

    def _on_api_error(self, msg):
        try:
            QMessageBox.critical(self, "Ошибка API", str(msg)[:500])
        except Exception:
            pass
        for btn in (self.analyze_text_btn, self.analyze_image_btn, self.parse_btn, self.parse_demo_btn, self.history_btn):
            try:
                if btn is not None:
                    btn.setEnabled(True)
            except Exception:
                pass


def main():
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
