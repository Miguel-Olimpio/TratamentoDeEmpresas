from pathlib import Path

import pandas as pd

from cnpj_pipeline import PipelineConfig, rodar_pipeline


def _criar_base_minima(base: Path) -> None:
    for pasta in ["estabelecimentos", "empresas", "municipios", "socios"]:
        (base / pasta).mkdir(parents=True, exist_ok=True)

    sep = ";"
    municipios_nome = f"F.K03200{chr(36)}Z.D50614.MUNICCSV"
    (base / "municipios" / municipios_nome).write_text("4733;JUIZ DE FORA\n", encoding="latin1")

    estabelecimento = [""] * 30
    estabelecimento[0] = "12345678"
    estabelecimento[1] = "0001"
    estabelecimento[2] = "99"
    estabelecimento[4] = "EMPRESA TESTE"
    estabelecimento[5] = "02"
    estabelecimento[10] = "20200101"
    estabelecimento[11] = "5611201"
    estabelecimento[12] = "4721102"
    estabelecimento[13] = "RUA"
    estabelecimento[14] = "CENTRAL"
    estabelecimento[15] = "100"
    estabelecimento[17] = "CENTRO"
    estabelecimento[18] = "36000000"
    estabelecimento[19] = "SP"
    estabelecimento[20] = "4733"
    estabelecimento[21] = "32"
    estabelecimento[22] = "999999999"
    estabelecimento[27] = "teste@example.com"
    (base / "estabelecimentos" / "TESTE.ESTABELE").write_text(sep.join(estabelecimento) + "\n", encoding="latin1")

    empresa = [""] * 7
    empresa[0] = "12345678"
    empresa[1] = "RAZAO TESTE LTDA"
    empresa[2] = "2062"
    empresa[4] = "10000,00"
    empresa[5] = "01"
    (base / "empresas" / "TESTE.EMPRECSV").write_text(sep.join(empresa) + "\n", encoding="latin1")

    socio = [""] * 4
    socio[0] = "12345678"
    socio[3] = "SOCIO TESTE"
    (base / "socios" / "TESTE.SOCIOCSV").write_text(sep.join(socio) + "\n", encoding="latin1")

    (base / "cnaes.csv").write_text(
        "codigo;descricao\n5611201;Restaurantes e similares\n4721102;Padaria e confeitaria\n",
        encoding="utf-8-sig",
    )


def test_pipeline_completo_com_filtros(tmp_path):
    _criar_base_minima(tmp_path)

    config = PipelineConfig(
        base_dir=tmp_path,
        ufs=("SP",),
        municipios=("Juiz de Fora",),
        cnaes=("5611-2/01",),
    )

    saida = rodar_pipeline(config)

    df = pd.read_csv(saida, sep=";", dtype=str, encoding="utf-8-sig")
    assert len(df) == 1
    row = df.iloc[0].to_dict()
    assert row["CNPJ básico"] == "12345678"
    assert row["CNPJ completo"] == "12345678/0001-99"
    assert row["UF"] == "SP"
    assert row["Município"] == "JUIZ DE FORA"
    assert row["Razão Social"] == "RAZAO TESTE LTDA"
    assert row["Descrição CNAE principal"] == "Restaurantes e similares"
    assert row["Sócios"] == "SOCIO TESTE"
