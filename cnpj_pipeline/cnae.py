"""Leitura e geração do mapa de CNAEs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

from .config import PipelineConfig
from .utils import digitos_cnae, get_logger, limpar_texto, salvar_csv


CNAE_XLS_URL = (
    "https://concla.ibge.gov.br/images/concla/downloads/revisao2007/"
    "PropCNAE20/CNAE20_Subclasses_EstruturaDetalhada.xls"
)


def baixar_xls_cnae(destino: Path) -> None:
    """Baixa o XLS oficial de CNAE do IBGE quando ele não existe localmente."""

    logger = get_logger()
    if destino.exists() and destino.stat().st_size > 0:
        logger.info("XLS de CNAE já existe: %s", destino)
        return

    logger.info("Baixando XLS oficial de CNAE: %s", CNAE_XLS_URL)
    response = requests.get(CNAE_XLS_URL, timeout=60)
    response.raise_for_status()
    destino.write_bytes(response.content)
    logger.info("Arquivo salvo: %s (%s bytes)", destino, len(response.content))


def extrair_cnaes_do_xls(xls_path: Path) -> pd.DataFrame:
    """Extrai códigos de subclasse CNAE e descrições do XLS do IBGE."""

    try:
        xls = pd.ExcelFile(xls_path, engine="xlrd")
    except Exception:
        xls = pd.ExcelFile(xls_path)

    registros: dict[str, str] = {}
    for sheet in xls.sheet_names:
        try:
            df = xls.parse(sheet_name=sheet, dtype=str).fillna("")
        except Exception:
            continue

        for _, row in df.iterrows():
            celulas = [str(value).strip() for value in row.values if str(value).strip()]
            if not celulas:
                continue

            codigo = next((digitos_cnae(celula) for celula in celulas if digitos_cnae(celula)), "")
            if not codigo:
                continue

            descricoes = [celula for celula in celulas if not digitos_cnae(celula)]
            if not descricoes:
                continue

            descricao = max(descricoes, key=lambda texto: sum(ch.isalpha() for ch in texto))
            registros.setdefault(codigo, " ".join(descricao.split()))

    return pd.DataFrame(sorted(registros.items()), columns=["codigo", "descricao"])


def gerar_cnaes(config: PipelineConfig) -> Path:
    """Gera/atualiza o arquivo local cnaes.csv."""

    logger = get_logger()
    xls_path = config.path("CNAE20_Subclasses_EstruturaDetalhada.xls")
    csv_path = config.path("cnaes.csv")

    baixar_xls_cnae(xls_path)
    logger.info("Extraindo subclasses de CNAE do XLS.")
    df = extrair_cnaes_do_xls(xls_path)
    salvar_csv(df, csv_path, config.separador, config.encoding_saida)
    logger.info("CNAEs gerados: %s códigos em %s", len(df), csv_path)
    return csv_path


def carregar_mapa_cnae(config: PipelineConfig) -> dict[str, str]:
    """Carrega o mapa de CNAE usando cnaes.csv ou o XLS oficial como fallback."""

    logger = get_logger()
    csv_path = config.path("cnaes.csv")
    if csv_path.exists():
        logger.info("Carregando CNAEs de %s", csv_path)
        df = pd.read_csv(csv_path, sep=config.separador, dtype=str, encoding=config.encoding_saida)
        colunas = {col.lower(): col for col in df.columns}
        if "codigo" in colunas and "descricao" in colunas:
            codigos = df[colunas["codigo"]].map(digitos_cnae)
            descricoes = df[colunas["descricao"]].map(limpar_texto)
            mapa = dict(zip(codigos, descricoes))
            mapa.pop("", None)
            logger.info("Mapa CNAE carregado: %s códigos.", len(mapa))
            return mapa
        logger.warning("cnaes.csv não possui colunas codigo;descricao.")

    logger.info("cnaes.csv não encontrado. Gerando a partir do XLS oficial.")
    gerar_cnaes(config)
    return carregar_mapa_cnae(config)
