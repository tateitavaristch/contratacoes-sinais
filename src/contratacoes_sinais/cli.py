"""CLI: coletar (bronze) e analisar (prata -> ouro)."""
import argparse, json, sys
from datetime import date
from . import collect as collector
from .engine import analyze, normalize
from .report import render

def main(argv=None):
    p = argparse.ArgumentParser(prog="contratacoes-sinais")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("coletar", help="coleta contratações reais e grava snapshot JSON")
    c.add_argument("--inicio", required=True); c.add_argument("--fim", required=True)
    c.add_argument("--modalidades", default="5,6,7")
    c.add_argument("--max-paginas", type=int, default=3)
    c.add_argument("--saida", default="snapshot.json")
    a = sub.add_parser("analisar", help="analisa snapshot e gera fila de sinais")
    a.add_argument("snapshot"); a.add_argument("--formato", choices=["md", "json"], default="md")
    args = p.parse_args(argv)
    if args.cmd == "coletar":
        mods = [int(x) for x in args.modalidades.split(",")]
        registros, meta = collector.collect(mods, args.inicio, args.fim, args.max_paginas)
        snap = {"coletado_em": date.today().isoformat(),
                "fonte": "Compras.gov.br Dados Abertos (espelho das contratações PNCP Lei 14.133), sem chave",
                "janela": [args.inicio, args.fim], "meta": meta,
                "registros": [normalize(r) for r in registros]}
        with open(args.saida, "w", encoding="utf-8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=1)
        print(f"{len(registros)} contratações coletadas -> {args.saida}")
        return 0
    with open(args.snapshot, encoding="utf-8") as f: snap = json.load(f)
    itens = snap["registros"]
    sinais = analyze(itens)
    if args.formato == "json":
        print(json.dumps({"total": len(itens), "sinais": sinais}, ensure_ascii=False, indent=1))
    else:
        meta = f"Fonte: {snap.get('fonte','')} · janela {snap.get('janela')} · coletado em {snap.get('coletado_em')}."
        print(render(sinais, len(itens), meta))
    return 0

if __name__ == "__main__":
    sys.exit(main())
