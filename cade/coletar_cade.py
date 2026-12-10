"""Coleta as publicações do Boletim de Serviço Eletrônico do SEI do CADE.

Lê a lista de publicações (todas as páginas necessárias para cobrir o período),
abre cada publicação nova e grava um JSON com os dados brutos de cada uma.
A montagem do título, da ementa e dos advogados é feita depois, pela tarefa agendada.

Uso:
    python cade/coletar_cade.py --desde 2026-12-08 --existentes ids.txt --saida novos.json
"""
import argparse
import json
import re
import sys
import time
from datetime import date, datetime, timedelta
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

FUSO = ZoneInfo("America/Sao_Paulo")
URL_LISTA = (
    "https://sei.cade.gov.br/sei/publicacoes/controlador_publicacoes.php"
    "?acao=publicacao_pesquisar&acao_origem=publicacao_pesquisar&id_orgao_publicacao=0"
    "&rdo_data_publicacao=I"
)
CABECALHOS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9",
}
DATA_RE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
FIM_TEXTO = re.compile(
    r"(documento assinado eletronicamente|a autenticidade deste documento|"
    r"refer[eê]ncia: processo)",
    re.I,
)


def limpar(texto):
    return re.sub(r"\s+", " ", texto or "").strip()


def para_iso(texto):
    m = DATA_RE.search(texto or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def obter(sessao, url, dados=None):
    erro = None
    for tentativa in range(3):
        try:
            if dados is None:
                r = sessao.get(url, timeout=60)
            else:
                r = sessao.post(url, data=dados, timeout=60)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            erro = e
            time.sleep(3 * (tentativa + 1))
    raise erro


def sopa(resposta):
    return BeautifulSoup(resposta.content, "html.parser")


def _coluna(nome):
    n = limpar(nome).lower()
    for chave, termo in (("protocolo", "protocolo"), ("descricao", "descri"), ("data", "data"),
                         ("unidade", "unidade"), ("resumo", "resumo")):
        if termo in n:
            return chave
    return None


def ler_lista(doc, url_base):
    """Devolve as publicações de uma página da lista."""
    itens, vistos = [], set()
    for a in doc.find_all("a", href=True):
        if "publicacao_visualizar" not in a["href"]:
            continue
        url = urljoin(url_base, a["href"].replace("&amp;", "&"))
        m = re.search(r"id_documento=(\d+)", url)
        if not m or m.group(1) in vistos:
            continue
        tr = a.find_parent("tr")
        if tr is None:
            continue
        vistos.add(m.group(1))
        celulas = [limpar(td.get_text(" ")) for td in tr.find_all("td", recursive=False)]
        cab = []
        tabela = tr.find_parent("table")
        if tabela is not None:
            for linha in tabela.find_all("tr"):
                ths = linha.find_all("th")
                if ths:
                    cab = [_coluna(th.get_text(" ")) for th in ths]
                    break
        item = {"id": m.group(1), "url": url}
        if cab and len(cab) == len(celulas):
            for nome, valor in zip(cab, celulas):
                if nome:
                    item[nome] = valor
        item.setdefault("protocolo", limpar(a.get_text(" ")))
        if not item.get("descricao"):
            for i, valor in enumerate(celulas):
                if valor == item["protocolo"] and i + 1 < len(celulas):
                    item["descricao"] = celulas[i + 1]
                    break
        data = para_iso(item.get("data", "")) or next((para_iso(c) for c in celulas if para_iso(c)), "")
        item["data"] = data
        itens.append(item)
    return itens


def proxima_pagina(sessao, doc, url_atual):
    link = doc.find("a", href=re.compile("publicacao_visualizar"))
    form = (link.find_parent("form") if link else None) or doc.find("form")
    if form is None:
        return None
    campos = {}
    for c in form.find_all(["input", "select", "textarea"]):
        nome = c.get("name")
        if not nome:
            continue
        if c.name == "input":
            tipo = (c.get("type") or "text").lower()
            if tipo in ("submit", "button", "image", "file", "reset"):
                continue
            if tipo in ("radio", "checkbox") and not c.has_attr("checked"):
                continue
            campos[nome] = c.get("value", "on" if tipo in ("radio", "checkbox") else "")
        elif c.name == "select":
            op = c.find("option", selected=True) or c.find("option")
            campos[nome] = op.get("value", op.get_text()) if op else ""
        else:
            campos[nome] = c.get_text()
    chave = next((k for k in campos if "paginaatual" in k.lower()), None)
    if chave is None:
        return None
    try:
        campos[chave] = str(int(campos[chave] or 0) + 1)
    except ValueError:
        campos[chave] = "1"
    return obter(sessao, urljoin(url_atual, form.get("action") or url_atual), campos)


def ler_documento(sessao, url):
    """Título e texto do documento, até a assinatura."""
    doc = sopa(obter(sessao, url))
    for lixo in doc(["script", "style", "noscript"]):
        lixo.decompose()
    paragrafos = [limpar(p.get_text(" ")) for p in doc.find_all("p")]
    paragrafos = [p for p in paragrafos if p]
    titulo, inicio = "", 0
    for i, p in enumerate(paragrafos):
        if len(p) < 250 and re.match(
            r"^(despacho|portaria|edital|pauta|ata|certid|resolu|ato normativo|emenda|aviso|extrato|"
            r"retifica|termo|ordem de servi|acordo|memorando|nota|parecer|voto|decis|informa)", p, re.I):
            titulo, inicio = p, i + 1
            break
    texto = []
    for p in paragrafos[inicio:]:
        if FIM_TEXTO.search(p):
            break
        texto.append(p)
    return titulo, "\n".join(texto)


def coletar(desde, ate, existentes, max_paginas):
    sessao = requests.Session()
    sessao.headers.update(CABECALHOS)
    resposta = obter(sessao, URL_LISTA)
    doc = sopa(resposta)
    no_periodo, vistos, pagina = [], set(), 1
    while True:
        itens = [i for i in ler_lista(doc, resposta.url) if i["id"] not in vistos]
        if not itens:
            if pagina == 1:
                titulo = limpar(doc.title.get_text()) if doc.title else ""
                raise RuntimeError(f"Nenhuma publicação reconhecida na lista (título da página: {titulo!r}).")
            break
        vistos.update(i["id"] for i in itens)
        no_periodo += [i for i in itens if i["data"] and desde <= i["data"] <= ate]
        datas = [i["data"] for i in itens if i["data"]]
        if datas and max(datas) < desde:
            break
        if pagina >= max_paginas:
            print(f"AVISO: parei na página {pagina} (limite). Pode haver publicações não lidas.", file=sys.stderr)
            break
        resposta = proxima_pagina(sessao, doc, resposta.url)
        if resposta is None:
            break
        doc = sopa(resposta)
        pagina += 1
        time.sleep(1)

    novos = []
    for item in no_periodo:
        if item["id"] in existentes:
            continue
        try:
            item["titulo_documento"], item["texto"] = ler_documento(sessao, item["url"])
        except Exception as e:  # registra e segue
            item["titulo_documento"], item["texto"], item["erro"] = "", "", str(e)
        novos.append(item)
        time.sleep(0.5)
    return novos, len(no_periodo), pagina


def main():
    hoje = datetime.now(FUSO).date()
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", default=(hoje - timedelta(days=3)).isoformat())
    ap.add_argument("--ate", default=hoje.isoformat())
    ap.add_argument("--existentes", help="arquivo com ids já gravados, um por linha")
    ap.add_argument("--saida", default="novos.json")
    ap.add_argument("--max-paginas", type=int, default=40)
    a = ap.parse_args()
    existentes = set()
    if a.existentes:
        with open(a.existentes, encoding="utf-8") as f:
            existentes = {l.strip() for l in f if l.strip()}
    novos, total, paginas = coletar(a.desde, a.ate, existentes, a.max_paginas)
    with open(a.saida, "w", encoding="utf-8") as f:
        json.dump(novos, f, ensure_ascii=False, indent=1)
    print(f"Período {a.desde} a {a.ate}: {paginas} página(s) lida(s), {total} publicação(ões) no período, "
          f"{len(novos)} nova(s) gravada(s) em {a.saida}.")


if __name__ == "__main__":
    main()
