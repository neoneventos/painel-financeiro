"""Lê a aba "Base Lançamentos" da planilha (só leitura) e gera o JSON que o painel usa.

Uso: python scripts/gerar_dados.py planilha.xlsx _site/data/lancamentos.json

Não altera a planilha: abre o arquivo baixado em modo somente leitura e lê os
valores que o Excel guardou (inclusive os das fórmulas), com o leitor calamine,
que aceita a formatação da planilha (o openpyxl não aceita).
"""
import datetime as dt
import json
import sys
import unicodedata
import zipfile
from pathlib import Path

from python_calamine import CalamineWorkbook


def sem_acento(s):
    return unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().strip().lower()


# coluna do painel -> começo do nome da coluna na planilha (sem acento, minúsculo)
COLUNAS = {
    "evento": "evento",
    "edicao": "edi",
    "data": "data",
    "tipo": "tipo",
    "categoria": "categoria",
    "descricao": "descri",
    "quantidade": "quantidade",
    "valor_unitario": "valor unit",
    "valor_bruto": "valor bruto",
    "forma_pagamento": "forma",
    "status": "status",
    "taxa": "taxa %",
    "valor_taxa": "valor taxa",
    "valor_liquido": "valor l",
    "receita_concedida": "receita concedida",
    "observacoes": "observa",
}
NUMERICAS = {"quantidade", "valor_unitario", "valor_bruto", "taxa", "valor_taxa", "valor_liquido", "receita_concedida"}


def numero(v):
    if v is None or v == "":
        return 0
    if isinstance(v, (int, float)):
        return round(float(v), 6)
    t = str(v).strip().replace("R$", "").replace(" ", "")
    pct = t.endswith("%")
    t = t.rstrip("%")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        x = float(t)
    except ValueError:
        return 0
    return x / 100 if pct else x


def data_iso(v):
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%Y-%m-%d")
    t = str(v or "").strip()
    if len(t) >= 10 and t[4] == "-" and t[7] == "-":
        return t[:10]
    partes = t.split("/")
    if len(partes) == 3 and all(p.isdigit() for p in partes):
        d, m, a = partes
        return f"{a}-{m.zfill(2)}-{d.zfill(2)}"
    return t


def texto(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def main(origem, destino):
    if not zipfile.is_zipfile(origem):
        sys.exit(
            "O arquivo baixado não é uma planilha do Excel. Provavelmente o link do OneDrive "
            "pede login: confira se ele é do tipo 'Qualquer pessoa com o link pode ver'."
        )
    wb = CalamineWorkbook.from_path(origem)
    aba = next((n for n in wb.sheet_names if sem_acento(n).startswith("base lan")), None)
    if aba is None:
        sys.exit(f"A aba 'Base Lançamentos' não foi encontrada. Abas: {wb.sheet_names}")

    cab_linha, idx = None, {}
    # skip_empty_area=False: a lista começa na linha 1, então o número da linha é o mesmo do Excel
    linhas = wb.get_sheet_by_name(aba).to_python(skip_empty_area=False)
    for n, row in enumerate(linhas[:20], start=1):
        nomes = [sem_acento(c) for c in row]
        if "evento" in nomes and any(x.startswith("tipo") for x in nomes):
            cab_linha = n
            for campo, prefixo in COLUNAS.items():
                idx[campo] = next((i for i, nome in enumerate(nomes) if nome.startswith(prefixo)), None)
            break
    if cab_linha is None:
        sys.exit("Não achei a linha de cabeçalho (Evento, Tipo...) na aba Base Lançamentos.")
    faltando = [c for c in ("evento", "tipo", "valor_liquido") if idx.get(c) is None]
    if faltando:
        sys.exit(f"Colunas não encontradas: {faltando}")

    rows = []
    for n, row in enumerate(linhas[cab_linha:], start=cab_linha + 1):
        def g(campo):
            i = idx.get(campo)
            return row[i] if i is not None and i < len(row) else None

        r = {"linha": n}
        for campo in COLUNAS:
            v = g(campo)
            if campo in NUMERICAS:
                r[campo] = numero(v)
            elif campo == "data":
                r[campo] = data_iso(v)
            else:
                r[campo] = texto(v)
        if not r["evento"] and not r["tipo"] and not r["descricao"]:
            continue
        rows.append(r)

    agora = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3)))
    saida = {
        "gerado_em": agora.isoformat(timespec="minutes"),
        "aba": aba,
        "linhas": len(rows),
        "rows": rows,
    }
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(saida, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(rows)} lançamentos lidos da aba '{aba}' -> {destino}")
    soma = lambda tipo: sum(r["valor_liquido"] for r in rows if r["tipo"].strip() == tipo)
    rec, des = soma("Receita"), soma("Despesa")
    print(f"Conferência: receita líquida {rec:,.2f} | despesas {des:,.2f} | resultado {rec - des:,.2f}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
