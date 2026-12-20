# contratacoes-sinais

Sinais explicáveis de anomalia em contratações públicas brasileiras, a
partir de dados abertos reais — cada sinal com regra, evidência,
fundamento legal e **explicações legítimas possíveis**. A saída é uma
**fila de revisão humana**, nunca uma acusação: o sistema não diz que
um órgão ou fornecedor fez algo errado; ele aponta padrões que merecem
leitura do registro original.

> **English summary:** Explainable anomaly signals over Brazilian
> public procurement open data (PNCP / Compras.gov.br, no API key).
> Seven versioned rules — direct-award values near the legal threshold,
> apparent contract splitting, short proposal deadlines, awards above
> estimate, high-value non-competitive awards, direct-contracting
> concentration and missing-value records — each emitting evidence,
> legal basis and plausible legitimate explanations. Signals for human
> review only, no verdicts, legal entities and public bodies only, no
> personal data. MIT license.

## O contexto: o maior fluxo de dinheiro público, publicado e pouco lido

Desde a Lei nº 14.133/2021, as contratações públicas brasileiras são
publicadas no **PNCP** (Portal Nacional de Contratações Públicas):
editais, dispensas, inexigibilidades, atas e contratos de todas as
esferas. É um volume enorme — só na janela de 1º a 5 de dezembro de
2026, o espelho federal registrou milhares de contratações em cinco
dias. O dado é público, mas ninguém lê milhares de registros por
semana: padrões como fracionamento aparente ou dispensa sempre colada
no limite legal só aparecem quando alguém cruza e compara.

É o mesmo problema que o **GovHub** (Ipea + UnB) enfrenta dentro do
governo — integrar e qualificar dados dos sistemas estruturantes com
arquitetura Medallion (bronze, prata, ouro) e cruzamento por chaves
conformadas. Este repositório aplica o método em miniatura, do lado de
fora, só com o que qualquer cidadão acessa: coleta datada (bronze),
normalização com chaves conformadas — CNPJ do órgão, número de
controle PNCP (prata) — e a fila de sinais (ouro).

## O que a ferramenta faz

1. **Coleta** contratações reais da Lei 14.133 pelo Compras.gov.br
   Dados Abertos (espelho oficial das publicações do PNCP, sem chave),
   com coleta educada: páginas limitadas e pausa entre chamadas.
2. **Normaliza** cada registro para campos conformados, descartando
   qualquer campo fora do esquema — só órgão (CNPJ), modalidade,
   objeto, valores e datas. Nenhum dado pessoal.
3. **Aplica 7 regras versionadas** (`rules.json`), cada uma com
   fundamento e explicações legítimas:

| Regra | Padrão sinalizado |
|---|---|
| `dispensa-perto-do-limite` | dispensa entre 90% e 100% do limite do art. 75 (2026: R$ 65.492,11; obras/engenharia R$ 130.984,20) |
| `fracionamento-aparente` | 3+ dispensas do mesmo órgão, objeto semelhante, em 30 dias, somando acima do limite |
| `prazo-proposta-curto` | pregão/concorrência com encerramento em menos de 10 dias corridos da publicação |
| `homologado-acima-do-estimado` | valor homologado mais de 10% acima do estimado |
| `inexigibilidade-valor-alto` | inexigibilidade acima de R$ 1 milhão |
| `concentracao-contratacao-direta` | órgão com mais de 70% de contratação direta no recorte (mín. 20) |
| `qualidade-do-registro` | contratação publicada sem valor estimado nem homologado |

4. **Entrega a fila** em Markdown ou JSON, ordenada por severidade,
   com os números de controle PNCP para abrir o registro original.

## Glossário curto

- **PNCP** — Portal Nacional de Contratações Públicas (Lei
  14.133/2021): onde as contratações são publicadas; cada uma tem um
  número de controle único.
- **Dispensa** — contratação direta permitida em hipóteses do art. 75,
  entre elas baixo valor (incisos I e II, limites atualizados por
  decreto todo ano).
- **Inexigibilidade** — contratação direta por inviabilidade de
  competição (art. 74): fornecedor exclusivo, serviço técnico
  especializado etc.
- **Fracionamento** — dividir uma contratação em várias menores para
  caber no limite de dispensa; o art. 75, §1º manda somar o exercício
  e objetos de mesma natureza justamente para coibir isso.
- **Homologado** — valor final adjudicado após a disputa; pode diferir
  do estimado na abertura.
- **Medallion** — bronze (coleta crua datada), prata (normalizado),
  ouro (produto); método do GovHub aplicado aqui em miniatura.

## Exemplo real

Snapshot coletado em 20/12/2026, janela de publicação de 1º a 5 de
dezembro de 2026, primeira página de cada modalidade (100 dispensas,
100 inexigibilidades, 100 pregões eletrônicos):

```
contratacoes-sinais analisar examples/snapshot-2026-12-01_05.json
```

Resultado: **300 contratações, 28 sinais** — 3 dispensas coladas no
limite legal, 7 inexigibilidades acima de R$ 1 milhão e 18 registros
sem valor publicado. Nenhum sinal de fracionamento nesse recorte
curto, o que é o comportamento esperado: a regra pede janela e
volume. A fila completa está em
[`examples/fila-de-sinais-exemplo.md`](examples/fila-de-sinais-exemplo.md).
É recorte de conveniência para demonstrar o formato, não amostra
estatística nem ranking de órgãos.

## Como rodar

Requer Python 3.10+, sem dependências.

```
PYTHONPATH=src python -m contratacoes_sinais coletar \
  --inicio 2026-12-01 --fim 2026-12-05 --modalidades 5,6,7 \
  --max-paginas 3 --saida snapshot.json
PYTHONPATH=src python -m contratacoes_sinais analisar snapshot.json
PYTHONPATH=src python -m contratacoes_sinais analisar snapshot.json --formato json
```

Modalidades do Compras.gov.br: 3 concorrência eletrônica, 5 pregão
eletrônico, 6 dispensa, 7 inexigibilidade.

## Testes

```
python -m unittest discover -s tests -v
```

8 testes sobre casos sintéticos (um por regra, caso limpo e
normalização que descarta campos fora do esquema), sem rede.

## Limites declarados

- **Sinal não é acusação.** Falso positivo é esperado e cada regra
  lista motivos legítimos comuns. Quem conclui é o humano que lê o
  registro original, a justificativa e a ata.
- **Recorte parcial.** A coleta pagina a fonte; órgão fora do recorte
  não foi analisado, e concentração/fracionamento dependem da janela.
- **Sem fornecedor nesta versão.** O registro de contratação não traz
  o vencedor; cruzar com resultados e com o `fornecedor-raio-x` é o
  passo seguinte, não uma promessa silenciosa.
- **Prazo aproximado.** A regra de prazo usa dias corridos como
  aproximação dos dias úteis do art. 55; serve para triagem.
- **Limites de dispensa datados.** Valores de 2026 (Decreto
  12.807/2025) em `rules.json`; atualizar a cada decreto anual.
- **Fonte pode oscilar.** A API direta do PNCP fechou conexões em
  testes de dez/2026; o coletor usa o espelho oficial do
  Compras.gov.br e registra fonte, janela e data em cada snapshot.
- Só pessoas jurídicas e órgãos; nenhum dado pessoal é coletado,
  guardado ou exibido.

## Licença

MIT. Dados: bases abertas federais (Lei de Acesso à Informação e
Política de Dados Abertos), com crédito às fontes em cada snapshot.
