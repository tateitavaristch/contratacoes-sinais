"""Relatório Markdown da fila de sinais (ouro)."""
from collections import Counter

def render(sinais, total, meta_coleta=""):
    c = Counter(s["severidade"] for s in sinais)
    linhas = ["# Fila de sinais — contratações públicas", "",
              f"Contratações analisadas: **{total}**. Sinais para revisão humana: **{len(sinais)}** "
              f"(alta: {c.get('alta',0)}, média: {c.get('media',0)}, baixa: {c.get('baixa',0)}).", ""]
    if meta_coleta: linhas += [meta_coleta, ""]
    linhas += ["> Sinal não é acusação. Cada item abaixo é um padrão que merece "
               "leitura humana do registro original no PNCP, com explicações "
               "legítimas possíveis. Falso positivo é esperado.", ""]
    for s in sinais:
        linhas += [f"## [{s['severidade'].upper()}] {s['titulo']}", "",
                   f"- **Evidência:** {s['evidencia']}",
                   f"- **Fundamento:** {s['fundamento']}",
                   "- **Explicações legítimas possíveis:** " + "; ".join(s["explicacoes_legitimas"]),
                   "- **Registros PNCP:** " + ", ".join(str(x) for x in s["contratacoes"] if x), ""]
    return "\n".join(linhas)
