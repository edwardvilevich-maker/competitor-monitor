"""
Сервис для парсинга веб-страниц (HTTP + Selenium).
"""
from typing import Any, Dict, List, Optional, Tuple

import httpx
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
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
        """Создать и настроить Selenium Chrome WebDriver."""
        options = Options()
        if settings.selenium_headless:
            options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument(f"user-agent={self.user_agent}")

        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        driver.set_page_load_timeout(self.timeout)
        return driver

    def parse_competitors(self) -> List[Dict[str, Any]]:
        """
        Собирает данные по сайтам конкурентов через Selenium.

        Возвращает список словарей с ключами:
        url, title, h1, first_paragraph, error.
        """
        results: List[Dict[str, Any]] = []
        urls = settings.competitor_urls or []
        if not urls:
            return results

        driver = self._create_driver()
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
                    item["title"] = driver.title or None

                    # h1
                    h1_elems = driver.find_elements(By.TAG_NAME, "h1")
                    if h1_elems:
                        item["h1"] = h1_elems[0].text.strip() or None

                    # первый содержательный абзац
                    p_elems = driver.find_elements(By.TAG_NAME, "p")
                    for p in p_elems:
                        text = p.text.strip()
                        if len(text) > 50:
                            item["first_paragraph"] = text[:500]
                            break

                except Exception as e:  # noqa: BLE001
                    item["error"] = str(e)

                results.append(item)
        finally:
            driver.quit()

        return results


parser_service = ParserService()

