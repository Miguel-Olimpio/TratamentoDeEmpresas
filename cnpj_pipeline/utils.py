"""Funções utilitárias reutilizadas pelas etapas do pipeline."""

from __future__ import annotations

import logging
import re
import unicodedata
from pathlib import Path

import pandas as pd

from .constants import ALIASES_COLUNAS


LOGGER_NAME = "cnpj_pipeline"


def get_logger() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)


def configurar_logging(log_path: Path) -> logging.Logger:
    """Configura logs em arquivo e terminal sem duplicar handlers."""

    logger = get_logger()
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return logger


def limpar_texto(value) -> str:
    if pd.isna(value):
        return ""
    return str(value).replace('"', "").strip()


def normalizar_texto(value) -> str:
    texto = limpar_texto(value).casefold()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch))
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


def somente_digitos(value) -> str:
    return re.sub(r"\D", "", limpar_texto(value))


def zfill_texto(value, tamanho: int) -> str:
    return limpar_texto(value).zfill(tamanho)


def formatar_data_receita(value) -> str:
    """Converte AAAAMMDD da Receita para AAAA/MM/DD."""

    texto = limpar_texto(value)
    if len(texto) == 8 and texto.isdigit():
        return f"{texto[:4]}/{texto[4:6]}/{texto[6:]}"
    return ""


def montar_cnpj(cnpj_basico, ordem, dv) -> str:
    return f"{zfill_texto(cnpj_basico, 8)}/{zfill_texto(ordem, 4)}-{zfill_texto(dv, 2)}"


def formatar_telefone(ddd, telefone) -> str:
    ddd = limpar_texto(ddd)
    telefone = limpar_texto(telefone)
    if not ddd or not telefone:
        return ""
    return f"({ddd}) {telefone}"


def montar_endereco(tipo_logradouro, logradouro, numero, complemento, bairro, municipio, uf) -> str:
    via = f"{limpar_texto(tipo_logradouro)} {limpar_texto(logradouro)}".strip()
    partes = [
        via,
        limpar_texto(numero),
        limpar_texto(complemento),
        limpar_texto(bairro),
        f"{limpar_texto(municipio)} - {limpar_texto(uf)}".strip(" -"),
    ]
    return ", ".join(parte for parte in partes if parte and parte != "-").strip().strip(",")


def digitos_cnae(value) -> str:
    digitos = somente_digitos(value)
    return digitos if len(digitos) == 7 else ""


def resolver_coluna(df: pd.DataFrame, nome: str, obrigatoria: bool = True) -> str | None:
    """Resolve uma coluna considerando nomes corretos e nomes antigos com mojibake."""

    candidatos = ALIASES_COLUNAS.get(nome, (nome,))
    for candidato in candidatos:
        if candidato in df.columns:
            return candidato
    if obrigatoria:
        raise RuntimeError(f"Coluna obrigatória não encontrada: {nome}")
    return None


def ordenar_colunas(df: pd.DataFrame, ordem: list[str]) -> pd.DataFrame:
    frente = [coluna for coluna in ordem if coluna in df.columns]
    resto = [coluna for coluna in df.columns if coluna not in frente]
    return df[frente + resto]


def salvar_csv(df: pd.DataFrame, path: Path, separador: str = ";", encoding: str = "utf-8-sig") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, sep=separador, index=False, encoding=encoding)
