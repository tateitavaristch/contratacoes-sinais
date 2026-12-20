"""Motor de sinais explicáveis sobre contratações normalizadas (prata -> ouro).

Cada sinal carrega regra, evidência, severidade e explicações legítimas
possíveis. Sinal não é acusação: é fila de revisão humana.
"""
import json, re, unicodedata
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

RULES = json.loads((Path(__file__).parent / "rules.json").read_text(encoding="utf-8"))
LIM_II = RULES["limites_dispensa_2026"]["art75_II_outros"]
LIM_I = RULES["limites_dispensa_2026"]["art75_I_obras_engenharia"]
ENG = ("obra", "engenharia", "construcao", "reforma predial", "pavimentacao",
       "manutencao de veiculo", "manutencao veicular")
STOP = set("de da do das dos e em para com por a o as os um uma ao aos na no nas nos".split())

def _norm_text(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))

def _tokens(s):
    return {t for t in re.findall(r"[a-z0-9]{4,}", _norm_text(s)) if t not in STOP}

def _data(s):
    if not s: return None
    try: return datetime.fromisoformat(str(s).replace("Z", "+00:00")).date()
    except ValueError:
        try: return date.fromisoformat(str(s)[:10])
        except ValueError: return None

def normalize(raw):
    """Bronze (registro da fonte) -> prata (campos conformados, só PJ/órgão)."""
    valor = raw.get("valorTotalHomologado") or raw.get("valorTotalEstimado")
    return {
        "numero_controle_pncp": raw.get("numeroControlePNCP"),
        "orgao_cnpj": raw.get("orgaoEntidadeCnpj"),
        "orgao": raw.get("orgaoEntidadeRazaoSocial"),
        "unidade": raw.get("unidadeOrgaoNomeUnidade"),
        "uf": raw.get("unidadeOrgaoUfSigla"),
        "modalidade_codigo": raw.get("codigoModalidade"),
        "modalidade": raw.get("modalidadeNome"),
        "amparo_legal": raw.get("amparoLegalNome"),
        "objeto": (raw.get("objetoCompra") or "")[:300],
        "valor_estimado": raw.get("valorTotalEstimado"),
        "valor_homologado": raw.get("valorTotalHomologado"),
        "valor": valor,
        "data_publicacao": str(raw.get("dataPublicacaoPncp") or "")[:10] or None,
        "data_encerramento_proposta": str(raw.get("dataEncerramentoPropostaPncp") or "")[:10] or None,
        "existe_resultado": raw.get("existeResultado"),
    }

def _sinal(regra_id, itens, evidencia):
    regra = next(r for r in RULES["regras"] if r["id"] == regra_id)
    return {"regra": regra_id, "titulo": regra["titulo"],
            "severidade": regra["severidade"], "fundamento": regra["fundamento"],
            "explicacoes_legitimas": regra["explicacoes_legitimas"],
            "evidencia": evidencia,
            "contratacoes": [i["numero_controle_pncp"] for i in itens]}

def _limite(item):
    obj = _norm_text(item["objeto"])
    return LIM_I if any(k in obj for k in ENG) else LIM_II

def analyze(items):
    sinais = []
    dispensas = [i for i in items if i["modalidade_codigo"] == 6]
    for i in items:
        v = i["valor"]
        if i["modalidade_codigo"] == 6 and v:
            lim = _limite(i)
            if 0.90 * lim <= v < lim:
                sinais.append(_sinal("dispensa-perto-do-limite", [i],
                    f"{i['orgao']} — dispensa de R$ {v:,.2f}, {v/lim:.0%} do limite de R$ {lim:,.2f} (2026). Objeto: {i['objeto'][:120]}"))
        if i["modalidade_codigo"] in (3, 5):
            pub, enc = _data(i["data_publicacao"]), _data(i["data_encerramento_proposta"])
            if pub and enc and 0 <= (enc - pub).days < 10:
                sinais.append(_sinal("prazo-proposta-curto", [i],
                    f"{i['orgao']} — {i['modalidade']} publicado em {pub} com encerramento em {enc} ({(enc-pub).days} dias corridos)."))
        est, hom = i["valor_estimado"], i["valor_homologado"]
        if est and hom and est > 0 and hom > 1.10 * est:
            sinais.append(_sinal("homologado-acima-do-estimado", [i],
                f"{i['orgao']} — estimado R$ {est:,.2f}, homologado R$ {hom:,.2f} (+{hom/est-1:.0%})."))
        if i["modalidade_codigo"] == 7 and v and v > 1_000_000:
            sinais.append(_sinal("inexigibilidade-valor-alto", [i],
                f"{i['orgao']} — inexigibilidade de R$ {v:,.2f}. Objeto: {i['objeto'][:120]}"))
        if not i["valor_estimado"] and not i["valor_homologado"]:
            sinais.append(_sinal("qualidade-do-registro", [i],
                f"{i['orgao']} — {i['modalidade']} sem valor estimado nem homologado no registro."))
    # Fracionamento aparente: mesmo órgão, objeto semelhante, 30 dias
    grupos = defaultdict(list)
    for i in dispensas:
        if i["valor"] and _data(i["data_publicacao"]):
            grupos[i["orgao_cnpj"]].append(i)
    for cnpj, lote in grupos.items():
        lote.sort(key=lambda x: x["data_publicacao"])
        for a in range(len(lote)):
            janela = [j for j in lote[a:] if (_data(j["data_publicacao"]) - _data(lote[a]["data_publicacao"])).days <= 30]
            base = _tokens(lote[a]["objeto"])
            semelhantes = [j for j in janela if j["valor"] < _limite(j) and len(base & _tokens(j["objeto"])) >= 2]
            soma = sum(j["valor"] for j in semelhantes)
            if len(semelhantes) >= 3 and soma > _limite(lote[a]):
                sinais.append(_sinal("fracionamento-aparente", semelhantes,
                    f"{lote[a]['orgao']} — {len(semelhantes)} dispensas de objeto semelhante em 30 dias somando R$ {soma:,.2f}, acima do limite de R$ {_limite(lote[a]):,.2f}."))
                break
    # Concentração de contratação direta por órgão
    por_orgao = defaultdict(list)
    for i in items: por_orgao[i["orgao_cnpj"]].append(i)
    for cnpj, lote in por_orgao.items():
        if len(lote) >= 20:
            diretas = [i for i in lote if i["modalidade_codigo"] in (6, 7)]
            if len(diretas) / len(lote) > 0.70:
                sinais.append(_sinal("concentracao-contratacao-direta", diretas[:5],
                    f"{lote[0]['orgao']} — {len(diretas)} de {len(lote)} contratações do recorte são dispensa/inexigibilidade ({len(diretas)/len(lote):.0%})."))
    ordem = {"alta": 0, "media": 1, "baixa": 2}
    return sorted(sinais, key=lambda s: ordem[s["severidade"]])
