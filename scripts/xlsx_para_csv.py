"""Converte as planilhas de Docentes e Componentes Curriculares (dados.ufs.br) para .csv,
no mesmo padrão dos CSVs do portal (separador vírgula, aspas, UTF-8).

Os componentes levam só as colunas usadas no ETL. Ementa e bibliografia têm quebras de
linha e não entram no esquema estrela.

Uso: python scripts/xlsx_para_csv.py <pasta_com_xlsx>   (padrão: hop/dados/)
"""
import csv
import sys
from pathlib import Path

import openpyxl

ARQUIVOS = {
    "doc-xlsx-docentes-da-ufs.xlsx": ("doc-csv-docentes-da-ufs.csv", None),
    "com-xlsx-componentes-curriculares-da-ufs.xlsx": (
        "com-csv-componentes-curriculares-da-ufs.csv",
        ["id_componente", "nivel", "tipo_componente", "codigo", "nome", "departamento",
         "ch_total", "cr_total", "ativo"]),
}


def converter(origem: Path, destino: Path, colunas):
    ws = openpyxl.load_workbook(origem, read_only=True).active
    linhas = ws.iter_rows(values_only=True)
    cabecalho = [str(c) for c in next(linhas)]
    idx = [cabecalho.index(c) for c in (colunas or cabecalho)]
    n = 0
    with destino.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL)
        w.writerow([cabecalho[i] for i in idx])
        for linha in linhas:
            if all(v is None for v in linha):
                continue
            w.writerow(["" if linha[i] is None else str(linha[i]).replace("\r", " ").replace("\n", " ")
                        for i in idx])
            n += 1
    print(f"{origem.name} -> {destino.name}: {n} linhas")


if __name__ == "__main__":
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "hop" / "dados"
    saida = Path(__file__).resolve().parent.parent / "hop" / "dados"
    for xlsx, (csv_nome, colunas) in ARQUIVOS.items():
        converter(pasta / xlsx, saida / csv_nome, colunas)
