# Fontes e método

## Fontes

- **Compras.gov.br Dados Abertos** — `modulo-contratacoes/1_consultarContratacoes_PNCP_14133`,
  sem chave, página mínima de 10 registros. Espelha as contratações da
  Lei 14.133 publicadas no PNCP. Modalidades usadas: 3 (concorrência
  eletrônica), 5 (pregão eletrônico), 6 (dispensa), 7 (inexigibilidade).
- **PNCP API de consulta** (`pncp.gov.br/api/consulta/v1/contratacoes/publicacao`)
  — fonte primária equivalente, também sem chave; oscilou nos testes de
  20/12/2026 (conexões fechadas sem resposta), por isso o coletor usa o
  espelho e declara a origem no snapshot.
- **Limites legais** — Lei nº 14.133/2021, art. 75, I e II, valores de
  2026 pelo Decreto nº 12.807/2025: R$ 130.984,20 (obras, engenharia,
  manutenção de veículos) e R$ 65.492,11 (demais compras e serviços).

## Método (Medallion em miniatura)

1. **Bronze** — coleta datada, páginas limitadas, pausa entre chamadas,
   metadados da coleta (fonte, janela, total na fonte) no snapshot.
2. **Prata** — normalização para esquema fechado: número de controle
   PNCP, CNPJ e nome do órgão, unidade, UF, modalidade, amparo legal,
   objeto truncado, valores estimado/homologado, datas. Campo fora do
   esquema é descartado na origem.
3. **Ouro** — 7 regras versionadas em `rules.json` geram a fila de
   sinais com evidência, fundamento e explicações legítimas.

## Falso positivo

Ainda não medido em amostra conferida manualmente — declarado como
limite. As regras foram calibradas para triagem: no snapshot de
exemplo (300 contratações reais de 01–05/12/2026), 28 sinais, nenhum
de severidade alta. A próxima etapa do projeto é conferir manualmente
uma amostra de sinais e publicar a taxa de falso alerta por regra.

## O que não entra

Dados pessoais, nomes de servidores, fornecedor vencedor (não consta
do registro de contratação), qualquer base institucional ou acesso de
cargo. Só dados abertos acessíveis a qualquer cidadão.
