# Regras para gravar as publicações do CADE no Curadoria Madrona

Cada item de `novos.json` (gerado por `coletar_cade.py`) vira um documento em `publicacoes/ID` no banco do app Curadoria Madrona (slug `4da06617-af0a-46d8-86fe-81d9ae521d67`).

Use apenas o que está no item (campos da lista e `texto` do documento). Não invente, não resuma além do pedido, não opine e não use travessão.

## Campos

| Campo | Como preencher |
|---|---|
| `id` | id do item (número do id_documento) |
| `protocolo` | protocolo do item |
| `data` | data de publicação, formato AAAA-MM-DD |
| `descricao` | descrição como veio da lista |
| `tipo` | a descrição sem o número (ex.: "Despacho SG 1573" vira "Despacho SG") |
| `unidade` | sigla da unidade, como veio da lista |
| `orgao` | "Conselho Administrativo de Defesa Econômica/" + unidade por extenso (tabela abaixo) |
| `titulo` | título do ato com capitalização do português |
| `advogados` | lista com os nomes completos de todos os advogados citados, na ordem do documento (lista vazia se não houver) |
| `ementa` | ver regras abaixo |
| `url` | link do protocolo |
| `incluida` | sempre `true` |
| `coletado_em` | data e hora atual, ISO 8601 UTC |

## Unidade por extenso

| Sigla | Por extenso |
|---|---|
| SG, SGA1, CGAA1 a CGAA11 e demais unidades da SG | Superintendência-Geral |
| Plenário, GAB1 a GAB6 | Tribunal Administrativo de Defesa Econômica |
| PRES, GAB-PRES | Presidência |
| DAP | Diretoria de Administração e Planejamento |
| SEAPE | Serviço de Administração de Pessoal |
| CORREG | Corregedoria |
| Outras | nome por extenso da unidade, se o documento informar; senão, a sigla |

## Título

Capitalização do português: maiúscula só no início, em nomes próprios e siglas. Exemplos:
- "DESPACHO SG Nº 1573/2026" vira "Despacho SG nº 1573/2026"
- "Edital nº 940, de 08 de dezembro de 2026"
- "Pauta da 190ª sessão do Circuito Deliberativo Virtual"
- "Portaria CADE nº 559, de 07 de dezembro de 2026"

## Ementa

**Atos com processo** (despachos, editais, certidões etc.), nesta ordem, com os rótulos do documento:
processo; partes; advogados; natureza da operação; decisão ou providência.

Exemplo:
"Ato de Concentração nº 08700.011300/2026-86. Requerentes: Inter Marketplace Intermediação de Negócios e Serviços Ltda. e Inter Food Ltda. Advogados: Eduardo Caminati, Marcio Bueno, Guilherme Misale e Matheus Carvalho. Decisão: aprovação sem restrições."

Os advogados são obrigatórios quando o documento os cita: o escritório usa esses nomes para acompanhar quais escritórios atuam nas operações.

**Pautas:** "Itens: Despacho Decisório 69 (processo 08700.000270/2018-72), ... Votação de 07/12/2026 a 14/12/2026."

**Atos administrativos** (portarias, ordens de serviço etc.): o objeto do ato em até duas frases, com as palavras do documento. Exemplo: "Define o fluxo de trabalho, as responsabilidades e os prazos para elaborar, validar e divulgar o Relatório de Gestão Integrado do exercício de 2026."

**Item com `erro`** (documento não abriu): use a descrição e o resumo da lista, e acrescente na ementa: "Documento não pôde ser lido na coleta."
