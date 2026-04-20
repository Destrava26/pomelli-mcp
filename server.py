#!/usr/bin/env python3
"""
Pomelli MCP Server
Automates Google Pomelli (labs.google.com/pomelli) via Playwright.

Usage:
  python3 server.py

Claude Code config (~/.claude/settings.json):
  {
    "mcpServers": {
      "pomelli": {
        "command": "python3",
        "args": ["/path/to/pomelli-mcp/server.py"]
      }
    }
  }
"""

import asyncio
import json
import sys
from mcp.server.fastmcp import FastMCP
from pomelli_client import PomelliClient

mcp = FastMCP(
    "pomelli-mcp",
    description="Automate Google Pomelli brand identity tool via Playwright",
)

_client = PomelliClient()


def _r(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


# ------------------------------------------------------------------
# Auth
# ------------------------------------------------------------------

@mcp.tool()
async def login() -> str:
    """Abre o browser para login Google no Pomelli e salva a sessão.

    IMPORTANTE: Abre uma janela de browser visível. O usuário deve
    completar o login manualmente. A sessão é salva em
    ~/.pomelli-mcp/cookies.json e reutilizada automaticamente.

    Returns:
        JSON com status do login
    """
    result = await _client.login()
    return _r(result)


@mcp.tool()
async def status() -> str:
    """Verifica se a sessão do Pomelli está ativa.

    Returns:
        JSON com status: ok (autenticado) ou not_authenticated (precisa login)
    """
    result = await _client.check_status()
    return _r(result)


# ------------------------------------------------------------------
# Exploração / Debug
# ------------------------------------------------------------------

@mcp.tool()
async def snapshot() -> str:
    """Mapeia elementos interativos da página atual do Pomelli.

    Útil quando uma ação falha — revela botões, inputs e links disponíveis.

    Returns:
        JSON com título, URL e lista de elementos interativos
    """
    result = await _client.snapshot()
    return _r(result)


@mcp.tool()
async def screenshot(filename: str = "/tmp/pomelli_debug.png") -> str:
    """Tira screenshot da página atual do Pomelli.

    Args:
        filename: Caminho onde salvar o PNG (padrão: /tmp/pomelli_debug.png)

    Returns:
        JSON com caminho do arquivo salvo
    """
    result = await _client.take_screenshot(filename)
    return _r(result)


# ------------------------------------------------------------------
# Marcas / Projetos
# ------------------------------------------------------------------

@mcp.tool()
async def list_brands() -> str:
    """Lista todas as marcas/projetos existentes no Pomelli.

    Returns:
        JSON com array de marcas (title, id, href)
    """
    result = await _client.list_brands()
    return _r(result)


@mcp.tool()
async def create_brand(name: str, description: str = "") -> str:
    """Cria uma nova marca no Pomelli.

    Args:
        name: Nome da marca (ex: "Triagem", "VendaProGov")
        description: Descrição do negócio (opcional)

    Returns:
        JSON com status e URL do projeto criado
    """
    result = await _client.create_brand(name, description)
    return _r(result)


@mcp.tool()
async def get_brand_kit(url_or_id: str = "") -> str:
    """Extrai o kit de marca atual: cores, fontes e assets.

    Args:
        url_or_id: ID ou URL do projeto (vazio = página atual do Pomelli)

    Returns:
        JSON com colors, fonts e assets URLs
    """
    result = await _client.get_brand_kit(url_or_id)
    return _r(result)


# ------------------------------------------------------------------
# Geração de conteúdo
# ------------------------------------------------------------------

@mcp.tool()
async def generate_content(prompt: str, content_type: str = "post") -> str:
    """Gera conteúdo on-brand via prompt no Pomelli.

    Args:
        prompt: Descrição do conteúdo desejado (ex: "Post para lançamento de produto SaaS")
        content_type: Tipo de conteúdo - post, story, banner, email (hint para o prompt)

    Returns:
        JSON com URLs das imagens geradas e URL da página
    """
    result = await _client.generate_content(prompt, content_type)
    return _r(result)


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
