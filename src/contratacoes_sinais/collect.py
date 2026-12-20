"""Coleta de contratações públicas (bronze) — Compras.gov.br Dados Abertos.

O endpoint modulo-contratacoes espelha as contratações da Lei 14.133
publicadas no PNCP, sem chave. A API direta do PNCP
(pncp.gov.br/api/consulta) é a fonte primária equivalente; em testes de
dez/2026 ela oscilou (conexões fechadas), por isso o coletor usa o
espelho oficial do Compras.gov.br e registra a origem em cada coleta.
"""
import json, time, urllib.parse, urllib.request

BASE = "https://dadosabertos.compras.gov.br/modulo-contratacoes/1_consultarContratacoes_PNCP_14133"
MODALIDADES = {3: "Concorrência - Eletrônica", 5: "Pregão - Eletrônico",
               6: "Dispensa", 7: "Inexigibilidade"}

def fetch_page(modalidade, ini, fim, pagina=1, tamanho=100, timeout=40):
    params = {"pagina": pagina, "tamanhoPagina": max(10, tamanho),
              "codigoModalidade": modalidade,
              "dataPublicacaoPncpInicial": ini, "dataPublicacaoPncpFinal": fim}
    url = BASE + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "User-Agent": "contratacoes-sinais/0.1 (dados abertos; contato via GitHub)",
        "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

def collect(modalidades, ini, fim, max_paginas=5, pausa=0.6):
    """Coleta educada: páginas limitadas, pausa entre chamadas, sem contornar limites."""
    registros, meta = [], []
    for mod in modalidades:
        pagina = 1
        while pagina <= max_paginas:
            d = fetch_page(mod, ini, fim, pagina)
            lote = d.get("resultado") or []
            registros.extend(lote)
            meta.append({"modalidade": mod, "pagina": pagina,
                         "total_registros_fonte": d.get("totalRegistros"),
                         "coletados": len(lote)})
            if len(lote) < 100 or pagina * 100 >= (d.get("totalRegistros") or 0):
                break
            pagina += 1
            time.sleep(pausa)
    return registros, meta
