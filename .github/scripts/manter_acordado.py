"""Visita o app público com um navegador de verdade, para ele não hibernar.

O Streamlit Community Cloud põe para dormir o app que fica sem visitas, e o
próximo visitante espera cerca de meio minuto. Uma requisição HTTP simples não
conta como visita: é preciso abrir a página num navegador, que estabelece a
sessão com o app. Se ele já estiver dormindo, a página mostra um botão para
acordá-lo — este script clica nele e espera o app subir.

Termina com erro se o app não aparecer, para a falha ficar visível no GitHub
Actions.

Uso:
    python manter_acordado.py [URL]
"""

import re
import sys

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

URL_PADRAO = "https://cref22.streamlit.app/"
BOTAO_ACORDAR = re.compile(r"get this app back up", re.IGNORECASE)
# Texto que só existe com o app de pé (título em app_publico.py).
TEXTO_DO_APP = "Mapa de Gestores - CREF22/ES"

ESPERA_CARGA = 90_000       # ms para a página responder
ESPERA_APP = 300_000        # ms para o app aparecer, inclusive depois de acordar
PERMANENCIA = 15_000        # ms com a sessão aberta, para contar como visita


def app_visivel(page) -> bool:
    """O app roda num iframe dentro da página do Community Cloud."""
    for frame in page.frames:
        try:
            if frame.get_by_text(TEXTO_DO_APP).first.is_visible():
                return True
        except Exception:
            # Frame recarregado no meio da consulta: tenta de novo na próxima volta.
            continue
    return False


def main() -> int:
    url = sys.argv[1] if len(sys.argv) > 1 else URL_PADRAO

    with sync_playwright() as p:
        navegador = p.chromium.launch()
        page = navegador.new_page(viewport={"width": 1280, "height": 900})
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=ESPERA_CARGA)

            acordado_agora = False
            prazo = ESPERA_APP
            passo = 2_000
            while prazo > 0:
                if app_visivel(page):
                    break
                botao = page.get_by_role("button", name=BOTAO_ACORDAR)
                if not acordado_agora and botao.count() and botao.first.is_visible():
                    print("App dormindo: clicando para acordar.")
                    botao.first.click()
                    acordado_agora = True
                page.wait_for_timeout(passo)
                prazo -= passo
            else:
                print(f"ERRO: o app não apareceu em {ESPERA_APP // 1000}s. URL final: {page.url}")
                return 1

            page.wait_for_timeout(PERMANENCIA)
            estado = "acordado por esta visita" if acordado_agora else "já estava de pé"
            print(f"OK: app no ar ({estado}).")
            return 0
        except PlaywrightTimeout as erro:
            print(f"ERRO: a página não respondeu a tempo: {erro}")
            return 1
        finally:
            navegador.close()


if __name__ == "__main__":
    raise SystemExit(main())
