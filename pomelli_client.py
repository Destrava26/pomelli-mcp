"""
Playwright wrapper para Google Pomelli.
Gerencia sessão via cookies persistentes.
"""

import asyncio
import json
import os
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Browser, BrowserContext, Page

POMELLI_URL = "https://labs.google.com/pomelli"
COOKIES_FILE = Path.home() / ".pomelli-mcp" / "cookies.json"
COOKIES_FILE.parent.mkdir(exist_ok=True)


class PomelliClient:
    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None

    async def _get_page(self) -> Page:
        if self._page and not self._page.is_closed():
            return self._page

        if not self._playwright:
            self._playwright = await async_playwright().start()

        if not self._browser or not self._browser.is_connected():
            self._browser = await self._playwright.chromium.launch(headless=True)

        self._context = await self._browser.new_context(
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
        )

        if COOKIES_FILE.exists():
            cookies = json.loads(COOKIES_FILE.read_text())
            await self._context.add_cookies(cookies)

        self._page = await self._context.new_page()
        return self._page

    async def close(self):
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._page = None
        self._browser = None
        self._playwright = None

    # ------------------------------------------------------------------
    # Auth
    # ------------------------------------------------------------------

    async def login(self) -> dict:
        """Abre browser visível para login Google. Salva cookies ao terminar."""
        await self.close()

        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()

        await page.goto(POMELLI_URL)

        print(">>> Browser aberto. Faça login com sua conta Google e aguarde redirecionar para o Pomelli.", flush=True)

        try:
            # Aguarda o usuário fazer login e chegar na URL do app (max 3 min)
            await page.wait_for_url(f"{POMELLI_URL}/**", timeout=180_000)
            await page.wait_for_load_state("networkidle")

            cookies = await context.cookies()
            COOKIES_FILE.write_text(json.dumps(cookies))

            return {"status": "ok", "message": "Login realizado. Cookies salvos em ~/.pomelli-mcp/cookies.json"}

        except Exception as e:
            return {"status": "error", "message": str(e)}

        finally:
            await browser.close()
            await playwright.stop()

    async def check_status(self) -> dict:
        page = await self._get_page()
        try:
            await page.goto(POMELLI_URL, wait_until="networkidle", timeout=30_000)
            if "accounts.google.com" in page.url:
                return {"status": "not_authenticated", "message": "Sessão expirada. Execute login() primeiro."}
            return {"status": "ok", "url": page.url}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    # ------------------------------------------------------------------
    # Exploração da interface
    # ------------------------------------------------------------------

    async def snapshot(self) -> dict:
        """Retorna HTML simplificado da página atual para debug."""
        page = await self._get_page()
        await page.goto(POMELLI_URL, wait_until="networkidle")
        title = await page.title()
        url = page.url
        # Extrai elementos interativos relevantes
        elements = await page.evaluate("""
            () => {
                const result = [];
                const selectors = ['button', 'input', 'textarea', 'a[href]', '[role="button"]'];
                selectors.forEach(sel => {
                    document.querySelectorAll(sel).forEach(el => {
                        const text = (el.innerText || el.placeholder || el.value || el.getAttribute('aria-label') || '').trim().slice(0, 80);
                        if (text) result.push({ tag: el.tagName.toLowerCase(), text, id: el.id, class: el.className.slice(0, 60) });
                    });
                });
                return result.slice(0, 50);
            }
        """)
        return {"status": "ok", "title": title, "url": url, "elements": elements}

    async def take_screenshot(self, filename: str = "/tmp/pomelli_debug.png") -> dict:
        page = await self._get_page()
        await page.screenshot(path=filename, full_page=True)
        return {"status": "ok", "path": filename}

    # ------------------------------------------------------------------
    # Ações principais
    # ------------------------------------------------------------------

    async def list_brands(self) -> dict:
        """Lista marcas/projetos existentes no Pomelli."""
        page = await self._get_page()
        try:
            await page.goto(POMELLI_URL, wait_until="networkidle")
            if "accounts.google.com" in page.url:
                return {"status": "error", "message": "Não autenticado. Execute login() primeiro."}

            brands = await page.evaluate("""
                () => {
                    const items = [];
                    // Tenta múltiplos padrões de cards de projeto
                    const candidates = [
                        ...document.querySelectorAll('[data-brand-id]'),
                        ...document.querySelectorAll('[class*="brand-card"]'),
                        ...document.querySelectorAll('[class*="project-card"]'),
                        ...document.querySelectorAll('article'),
                    ];
                    candidates.forEach(el => {
                        const title = el.querySelector('h2,h3,[class*="title"],[class*="name"]')?.innerText?.trim();
                        const id = el.dataset.brandId || el.dataset.projectId || el.id;
                        if (title) items.push({ title, id, href: el.querySelector('a')?.href });
                    });
                    return items.slice(0, 20);
                }
            """)

            return {"status": "ok", "brands": brands, "url": page.url}

        except Exception as e:
            return {"status": "error", "message": str(e)}

    async def create_brand(self, name: str, description: str = "") -> dict:
        """Cria uma nova marca no Pomelli."""
        page = await self._get_page()
        try:
            await page.goto(POMELLI_URL, wait_until="networkidle")
            if "accounts.google.com" in page.url:
                return {"status": "error", "message": "Não autenticado. Execute login() primeiro."}

            # Tenta clicar em botão de criar nova marca
            created = False
            for selector in [
                'button:has-text("New brand")',
                'button:has-text("Create")',
                'button:has-text("New")',
                '[aria-label*="new" i]',
                '[aria-label*="create" i]',
                'a:has-text("New brand")',
            ]:
                try:
                    await page.click(selector, timeout=3_000)
                    created = True
                    break
                except Exception:
                    continue

            if not created:
                snap = await self.take_screenshot("/tmp/pomelli_create_fail.png")
                return {
                    "status": "needs_exploration",
                    "message": "Não encontrei botão de criação. Use snapshot() ou screenshot() para ver o estado atual.",
                    "screenshot": snap["path"],
                }

            await page.wait_for_load_state("networkidle")

            # Preenche nome da marca
            for selector in ['input[placeholder*="brand" i]', 'input[placeholder*="name" i]', 'input[type="text"]']:
                try:
                    await page.fill(selector, name, timeout=3_000)
                    break
                except Exception:
                    continue

            return {"status": "ok", "message": f"Marca '{name}' criada", "url": page.url}

        except Exception as e:
            return {"status": "error", "message": str(e)}

    async def get_brand_kit(self, url_or_id: str = "") -> dict:
        """Extrai cores, fontes e assets de uma marca."""
        page = await self._get_page()
        try:
            target_url = f"{POMELLI_URL}/{url_or_id}" if url_or_id else POMELLI_URL
            await page.goto(target_url, wait_until="networkidle")

            data = await page.evaluate("""
                () => {
                    // Extrai cores via computed styles e data-attributes
                    const colors = new Set();
                    document.querySelectorAll('[data-color],[class*="swatch"],[class*="color-"]').forEach(el => {
                        const bg = window.getComputedStyle(el).backgroundColor;
                        if (bg && bg !== 'rgba(0, 0, 0, 0)') colors.add(bg);
                        const hex = el.dataset.color || el.dataset.hex;
                        if (hex) colors.add(hex);
                    });

                    // Extrai fontes
                    const fonts = new Set();
                    document.querySelectorAll('[class*="font"],[data-font]').forEach(el => {
                        const f = window.getComputedStyle(el).fontFamily;
                        if (f) fonts.add(f.split(',')[0].replace(/['"]/g, '').trim());
                    });

                    // Extrai imagens/logos
                    const assets = [];
                    document.querySelectorAll('img[src*="logo"],img[alt*="logo" i],[class*="logo"] img').forEach(img => {
                        assets.push(img.src);
                    });

                    return {
                        colors: [...colors].slice(0, 10),
                        fonts: [...fonts].slice(0, 5),
                        assets: [...new Set(assets)].slice(0, 5),
                        url: window.location.href,
                    };
                }
            """)

            return {"status": "ok", "brand_kit": data}

        except Exception as e:
            return {"status": "error", "message": str(e)}

    async def generate_content(self, prompt: str, content_type: str = "post") -> dict:
        """Gera conteúdo on-brand via prompt."""
        page = await self._get_page()
        try:
            await page.goto(POMELLI_URL, wait_until="networkidle")
            if "accounts.google.com" in page.url:
                return {"status": "error", "message": "Não autenticado. Execute login() primeiro."}

            # Tenta encontrar campo de prompt
            filled = False
            for selector in [
                'textarea[placeholder*="prompt" i]',
                'textarea[placeholder*="describe" i]',
                'textarea[placeholder*="create" i]',
                'input[placeholder*="prompt" i]',
                'textarea',
            ]:
                try:
                    await page.fill(selector, prompt, timeout=3_000)
                    filled = True
                    break
                except Exception:
                    continue

            if not filled:
                return {
                    "status": "needs_exploration",
                    "message": "Campo de prompt não encontrado. Use snapshot() para mapear a interface.",
                }

            # Tenta clicar em gerar
            for selector in [
                'button[type="submit"]',
                'button:has-text("Generate")',
                'button:has-text("Create")',
            ]:
                try:
                    await page.click(selector, timeout=3_000)
                    break
                except Exception:
                    continue

            await page.wait_for_load_state("networkidle")

            # Coleta URLs de imagens geradas
            images = await page.evaluate("""
                () => [...document.querySelectorAll('img[src*="lh3"],img[src*="generated"],img[class*="result"]')]
                    .map(img => img.src)
                    .filter(src => src.startsWith('http'))
                    .slice(0, 10)
            """)

            return {"status": "ok", "images": images, "url": page.url}

        except Exception as e:
            return {"status": "error", "message": str(e)}
