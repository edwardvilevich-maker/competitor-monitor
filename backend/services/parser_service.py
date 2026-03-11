"""
Сервис для парсинга веб-страниц (HTTP + Selenium).
Парсер конкурентов имитирует поведение реального пользователя.
"""
import random
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from backend.config import settings


class ParserService:
    """Парсинг веб-страниц."""

    def __init__(self) -> None:
        self.timeout = settings.parser_timeout
        self.user_agent = settings.parser_user_agent

    async def parse_url(
        self,
        url: str,
    ) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
        """
        Парсит URL и извлекает title, h1, первый абзац (HTTP-клиент).

        Returns:
            Tuple[title, h1, first_paragraph, error]
        """
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
            ) as client:
                response = await client.get(
                    url,
                    headers={"User-Agent": self.user_agent},
                )
                response.raise_for_status()

                html = response.text
                soup = BeautifulSoup(html, "lxml")

                title = None
                title_tag = soup.find("title")
                if title_tag:
                    title = title_tag.get_text(strip=True)

                h1 = None
                h1_tag = soup.find("h1")
                if h1_tag:
                    h1 = h1_tag.get_text(strip=True)

                first_paragraph: Optional[str] = None
                main_content = soup.find(["main", "article"]) or soup.find("body")
                if main_content:
                    for p in main_content.find_all("p"):
                        text = p.get_text(strip=True)
                        if len(text) > 50:
                            first_paragraph = text[:500]
                            break

                return title, h1, first_paragraph, None

        except httpx.TimeoutException:
            return None, None, None, "Превышено время ожидания запроса"
        except httpx.HTTPStatusError as e:
            return None, None, None, f"HTTP ошибка: {e.response.status_code}"
        except httpx.RequestError as e:
            return None, None, None, f"Ошибка запроса: {str(e)}"
        except Exception as e:  # noqa: BLE001
            return None, None, None, f"Неизвестная ошибка: {str(e)}"

    def _create_driver(self) -> webdriver.Chrome:
        """Создать и настроить Selenium Chrome WebDriver (имитация реального пользователя)."""
        options = Options()
        if settings.selenium_headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_argument(f"user-agent={self.user_agent}")
        # Окно как у обычного пользователя
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--start-maximized")

        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        # Увеличенный таймаут для тяжёлых страниц
        driver.set_page_load_timeout(settings.parser_timeout * 3)
        driver.implicitly_wait(5)
        return driver

    def _human_delay(self, min_sec: float = 1.0, max_sec: float = 2.5) -> None:
        """Случайная пауза, имитирующая пользователя."""
        time.sleep(random.uniform(min_sec, max_sec))

    def _dismiss_cookie_banner(self, driver: webdriver.Chrome) -> None:
        """Попытка закрыть типичный баннер про куки (без ошибок при отсутствии)."""
        selectors = [
            "button[data-accept-cookies]",
            "[data-cookie-accept]",
            ".cookie-accept",
            ".cookie-consent button",
            "[id*='cookie'] button",
            "[class*='cookie'] button",
        ]
        for selector in selectors:
            try:
                btn = driver.find_element(By.CSS_SELECTOR, selector)
                if btn and btn.is_displayed():
                    btn.click()
                    self._human_delay(0.5, 1.0)
                    break
            except Exception:
                continue

    def _scroll_like_user(self, driver: webdriver.Chrome) -> None:
        """Прокрутка страницы вниз, чтобы подгрузить контент (lazy load)."""
        try:
            body = driver.find_element(By.TAG_NAME, "body")
            for _ in range(3):
                body.send_keys(Keys.PAGE_DOWN)
                self._human_delay(0.4, 0.9)
        except Exception:
            pass

    def _extract_from_html(self, html: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """Извлечь title, h1 и первый содержательный абзац из HTML (BeautifulSoup)."""
        soup = BeautifulSoup(html, "lxml")
        title = None
        t = soup.find("title")
        if t:
            title = t.get_text(strip=True) or None
        h1 = None
        h1_tag = soup.find("h1")
        if h1_tag:
            h1 = h1_tag.get_text(strip=True) or None
        first_paragraph: Optional[str] = None
        for main in soup.find_all(["main", "article", "div"], class_=lambda c: c and ("content" in str(c).lower() or "body" in str(c).lower())):
            for p in main.find_all("p"):
                text = p.get_text(strip=True)
                if len(text) > 40:
                    first_paragraph = text[:500]
                    return title, h1, first_paragraph
        main_content = soup.find("main") or soup.find("article") or soup.find("body")
        if main_content:
            for p in main_content.find_all("p"):
                text = p.get_text(strip=True)
                if len(text) > 40:
                    first_paragraph = text[:500]
                    break
        return title, h1, first_paragraph

    def parse_competitors(self) -> List[Dict[str, Any]]:
        """
        Собирает данные по сайтам конкурентов через Selenium.
        Имитирует поведение пользователя: ожидание загрузки, паузы, прокрутка, снятие куки.
        """
        results: List[Dict[str, Any]] = []
        urls = settings.competitor_urls or []
        if not urls:
            return results

        driver = self._create_driver()
        wait = WebDriverWait(driver, 15)
        try:
            for url in urls:
                item: Dict[str, Any] = {
                    "url": url,
                    "title": None,
                    "h1": None,
                    "first_paragraph": None,
                    "error": None,
                }
                try:
                    driver.get(url)
                    # Ждём готовности DOM
                    wait.until(lambda d: d.execute_script("return document.readyState") == "complete")
                    self._human_delay(1.2, 2.5)
                    # Пробуем убрать баннер куки
                    self._dismiss_cookie_banner(driver)
                    self._human_delay(0.5, 1.2)
                    # Прокрутка для подгрузки контента
                    self._scroll_like_user(driver)
                    self._human_delay(0.8, 1.5)
                    # Данные из текущего HTML после отрисовки
                    item["title"] = driver.title or None
                    html = driver.page_source
                    title_soup, h1_soup, para_soup = self._extract_from_html(html)
                    if title_soup and not item["title"]:
                        item["title"] = title_soup
                    if h1_soup:
                        item["h1"] = h1_soup
                    if para_soup:
                        item["first_paragraph"] = para_soup
                    # Если BeautifulSoup ничего не нашёл — пробуем через Selenium
                    if not item["h1"]:
                        h1_elems = driver.find_elements(By.TAG_NAME, "h1")
                        if h1_elems:
                            item["h1"] = h1_elems[0].text.strip() or None
                    if not item["first_paragraph"]:
                        for p in driver.find_elements(By.TAG_NAME, "p"):
                            text = (p.text or "").strip()
                            if len(text) > 40:
                                item["first_paragraph"] = text[:500]
                                break
                except Exception as e:  # noqa: BLE001
                    item["error"] = str(e)
                results.append(item)
                # Пауза между сайтами, как у пользователя
                self._human_delay(1.0, 2.0)
        finally:
            driver.quit()

        return results


parser_service = ParserService()

