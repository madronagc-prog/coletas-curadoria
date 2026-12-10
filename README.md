# Coletas da Curadoria Madrona

Código usado pelas tarefas agendadas que alimentam as abas do app Curadoria Madrona.

## CADE

- `cade/coletar_cade.py`: lê o Boletim de Serviço Eletrônico do SEI do CADE (todas as páginas necessárias para o período), abre cada publicação nova e gera um arquivo `novos.json`.
- `cade/REGRAS.md`: regras para transformar cada publicação no registro da aba CADE (órgão, título, advogados e ementa).

A tarefa agendada roda o script, aplica as regras e grava o resultado no banco do app.

## Requisitos do ambiente

O ambiente da tarefa precisa ter, em **Network access > Limited > Allowed domains**:

```
sei.cade.gov.br
www2.aneel.gov.br
```

e a opção **Allow package managers** marcada.
