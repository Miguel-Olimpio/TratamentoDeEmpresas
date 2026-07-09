"""Etapas do pipeline de preparação da base de empresas."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import pandas as pd

from .cnae import carregar_mapa_cnae, gerar_cnaes as gerar_cnaes_arquivo
from .config import PipelineConfig
from .constants import (
    COLUNAS_PRIMEIRA_FILTRAGEM,
    NATUREZA_JURIDICA_MAP,
    ORDEM_FINAL,
    PORTE_MAP,
    SITUACAO_MAP,
)
from .utils import (
    configurar_logging,
    digitos_cnae,
    formatar_data_receita,
    formatar_telefone,
    get_logger,
    limpar_texto,
    montar_cnpj,
    montar_endereco,
    normalizar_texto,
    ordenar_colunas,
    resolver_coluna,
    salvar_csv,
    zfill_texto,
)


def _remover_arquivo_gerado(path: Path) -> None:
    if path.exists():
        path.unlink()
        get_logger().info("Arquivo de saída antigo removido: %s", path)


def _carregar_municipios(config: PipelineConfig) -> dict[str, str]:
    path = config.path("municipios", "F.K03200$Z.D50614.MUNICCSV")
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de municípios não encontrado: {path}")

    df = pd.read_csv(path, sep=config.separador, header=None, dtype=str, encoding=config.encoding_receita)
    df[0] = df[0].map(lambda value: zfill_texto(value, 4))
    df[1] = df[1].map(limpar_texto)
    mapa = dict(zip(df[0], df[1]))
    get_logger().info("Mapa de municípios carregado: %s códigos.", len(mapa))
    return mapa


def _filtrar_municipios(
    codigos: pd.Series,
    nomes: pd.Series,
    config: PipelineConfig,
) -> pd.Series:
    mask = pd.Series(True, index=codigos.index)

    if config.municipios_codigos:
        mask &= codigos.isin(set(config.municipios_codigos))

    if config.municipios:
        nomes_alvo = {normalizar_texto(nome) for nome in config.municipios}
        mask &= nomes.map(normalizar_texto).isin(nomes_alvo)

    return mask


def _filtrar_cnaes(cnae_principal: pd.Series, cnae_secundario: pd.Series, cnaes_alvo: tuple[str, ...]) -> pd.Series:
    """Filtra por CNAE principal ou secundário.

    A Receita fornece CNAEs como texto, muitas vezes separados por vírgula no
    campo secundário. Esta função normaliza tudo para dígitos antes de comparar.
    """

    if not cnaes_alvo:
        return pd.Series(True, index=cnae_principal.index)

    alvo = set(cnaes_alvo)
    principal_match = cnae_principal.map(digitos_cnae).isin(alvo)

    def contem_cnae_alvo(value: object) -> bool:
        codigos = [digitos_cnae(item) for item in limpar_texto(value).split(",")]
        return any(codigo in alvo for codigo in codigos if codigo)

    secundario_match = cnae_secundario.map(contem_cnae_alvo)
    return principal_match | secundario_match


def primeira_filtragem(config: PipelineConfig) -> Path:
    """Filtra estabelecimentos por UF, situação cadastral e município opcional."""

    logger = configurar_logging(config.path("primeira_filtragem.log"))
    municipios_map = _carregar_municipios(config)
    arquivos = config.glob("estabelecimentos", "*.ESTABELE")
    if not arquivos:
        raise FileNotFoundError("Nenhum arquivo .ESTABELE encontrado em estabelecimentos/")

    saida = config.path("primeiraFiltragem.csv")
    _remover_arquivo_gerado(saida)

    logger.info("Arquivos ESTABELE encontrados: %s", len(arquivos))
    logger.info("Filtro UF: %s", "todas" if config.todas_ufs else ", ".join(config.ufs))
    logger.info("Filtro situação cadastral: %s", ", ".join(config.situacoes))
    if config.municipios or config.municipios_codigos:
        logger.info("Filtro município: nomes=%s códigos=%s", config.municipios, config.municipios_codigos)
    if config.cnaes:
        logger.info("Filtro CNAE: %s", ", ".join(config.cnaes))

    cabecalho_escrito = False
    total_salvos = 0

    for arquivo in arquivos:
        logger.info("Processando: %s", arquivo)
        for index, chunk in enumerate(
            pd.read_csv(
                arquivo,
                sep=config.separador,
                header=None,
                dtype=str,
                encoding=config.encoding_receita,
                chunksize=config.chunksize,
                low_memory=False,
            ),
            start=1,
        ):
            if chunk.shape[1] < 30:
                logger.warning("Chunk %s: colunas insuficientes (%s).", index, chunk.shape[1])
                continue

            uf = chunk[19].map(limpar_texto).str.upper()
            situacao = chunk[5].map(limpar_texto).str.zfill(2)
            cod_municipio = chunk[20].map(lambda value: zfill_texto(value, 4))
            nome_municipio = cod_municipio.map(municipios_map).fillna(cod_municipio)
            cnae_principal = chunk[11].map(limpar_texto)
            cnae_secundario = chunk[12].map(limpar_texto)

            mask = situacao.isin(set(config.situacoes))
            if not config.todas_ufs:
                mask &= uf.isin(set(config.ufs))
            mask &= _filtrar_municipios(cod_municipio, nome_municipio, config)
            mask &= _filtrar_cnaes(cnae_principal, cnae_secundario, config.cnaes)

            if not mask.any():
                continue

            selecionado = chunk.loc[mask].copy()
            selecionado["_uf"] = uf[mask]
            selecionado["_cod_municipio"] = cod_municipio[mask]
            selecionado["_municipio"] = nome_municipio[mask]

            selecionado["CNPJ básico"] = selecionado[0].map(lambda value: zfill_texto(value, 8))
            selecionado["CNPJ completo"] = selecionado.apply(lambda row: montar_cnpj(row[0], row[1], row[2]), axis=1)
            selecionado["Nome fantasia"] = selecionado[4].map(limpar_texto)
            selecionado["Situação cadastral"] = selecionado[5].map(lambda value: SITUACAO_MAP.get(limpar_texto(value), "Desconhecida"))
            selecionado["UF"] = selecionado["_uf"]
            selecionado["Município"] = selecionado["_municipio"]
            selecionado["Código Município"] = selecionado["_cod_municipio"]
            selecionado["Endereço completo"] = selecionado.apply(
                lambda row: montar_endereco(row[13], row[14], row[15], row[16], row[17], row["_municipio"], row["_uf"]),
                axis=1,
            )
            selecionado["CNAE principal"] = cnae_principal[mask]
            selecionado["CNAE secundário"] = cnae_secundario[mask]
            selecionado["CEP"] = selecionado[18].map(limpar_texto)
            selecionado["Telefone 1"] = selecionado.apply(lambda row: formatar_telefone(row[21], row[22]), axis=1)
            selecionado["Telefone 2"] = selecionado.apply(lambda row: formatar_telefone(row[23], row[24]), axis=1)
            selecionado["E-mail"] = selecionado[27].map(limpar_texto)
            selecionado["Data de Início"] = selecionado[10].map(formatar_data_receita)

            out = selecionado[COLUNAS_PRIMEIRA_FILTRAGEM]
            out.to_csv(
                saida,
                sep=config.separador,
                index=False,
                header=not cabecalho_escrito,
                mode="a",
                encoding=config.encoding_saida,
            )
            cabecalho_escrito = True
            total_salvos += len(out)
            logger.info("Chunk %s: salvos %s registros. Acumulado: %s", index, len(out), total_salvos)

    if not cabecalho_escrito:
        pd.DataFrame(columns=COLUNAS_PRIMEIRA_FILTRAGEM).to_csv(
            saida,
            sep=config.separador,
            index=False,
            encoding=config.encoding_saida,
        )
        logger.warning("Nenhum registro passou pelos filtros. Arquivo vazio com cabeçalho criado: %s", saida)

    logger.info("Primeira filtragem concluída. Registros salvos: %s", total_salvos)
    return saida


def segunda_filtragem(config: PipelineConfig) -> Path:
    """Cruza os estabelecimentos filtrados com os dados cadastrais de empresas."""

    logger = configurar_logging(config.path("segunda_filtragem.log"))
    entrada = config.path("primeiraFiltragem.csv")
    saida = config.path("segundaFiltragem.csv")
    if not entrada.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {entrada}")

    df_estabelecimentos = pd.read_csv(entrada, sep=config.separador, dtype=str, encoding=config.encoding_saida)
    col_cnpj = resolver_coluna(df_estabelecimentos, "CNPJ básico")
    df_estabelecimentos[col_cnpj] = df_estabelecimentos[col_cnpj].map(lambda value: zfill_texto(value, 8))
    cnpjs_alvo = set(df_estabelecimentos[col_cnpj].dropna().unique())
    logger.info("CNPJs únicos na primeira filtragem: %s", len(cnpjs_alvo))

    linhas = []
    arquivos = config.glob("empresas", "*.EMPRECSV")
    if not arquivos:
        raise FileNotFoundError("Nenhum arquivo .EMPRECSV encontrado em empresas/")

    for arquivo in arquivos:
        logger.info("Processando EMPRECSV: %s", arquivo)
        for chunk in pd.read_csv(
            arquivo,
            sep=config.separador,
            header=None,
            dtype=str,
            encoding=config.encoding_receita,
            chunksize=config.chunksize,
            low_memory=False,
        ):
            if chunk.shape[1] < 6:
                continue
            cnpj_basico = chunk[0].map(lambda value: zfill_texto(value, 8))
            mask = cnpj_basico.isin(cnpjs_alvo)
            if not mask.any():
                continue
            linhas.append(
                pd.DataFrame(
                    {
                        "CNPJ básico": cnpj_basico[mask],
                        "Razão Social": chunk.loc[mask, 1].map(limpar_texto),
                        "Natureza Jurídica (código)": chunk.loc[mask, 2].map(limpar_texto),
                        "Capital Social": chunk.loc[mask, 4].map(limpar_texto),
                        "Porte (código)": chunk.loc[mask, 5].map(limpar_texto),
                        "EFR": chunk.loc[mask, 6].map(limpar_texto) if chunk.shape[1] > 6 else "",
                    }
                )
            )

    if linhas:
        df_empresas = pd.concat(linhas, ignore_index=True)
    else:
        df_empresas = pd.DataFrame(
            columns=["CNPJ básico", "Razão Social", "Natureza Jurídica (código)", "Capital Social", "Porte (código)", "EFR"]
        )

    df_empresas = df_empresas.dropna(subset=["CNPJ básico"])
    df_empresas = df_empresas.groupby("CNPJ básico", as_index=False).first()
    df_empresas["Porte"] = df_empresas["Porte (código)"].map(PORTE_MAP).fillna("Não informado")
    df_empresas["Natureza Jurídica"] = df_empresas["Natureza Jurídica (código)"].map(NATUREZA_JURIDICA_MAP)
    df_empresas["Natureza Jurídica"] = df_empresas["Natureza Jurídica"].fillna(df_empresas["Natureza Jurídica (código)"])

    resultado = df_estabelecimentos.merge(df_empresas, left_on=col_cnpj, right_on="CNPJ básico", how="left")
    if col_cnpj != "CNPJ básico" and "CNPJ básico_y" in resultado.columns:
        resultado.drop(columns=["CNPJ básico_y"], inplace=True)
        resultado.rename(columns={col_cnpj: "CNPJ básico"}, inplace=True)

    salvar_csv(resultado, saida, config.separador, config.encoding_saida)
    logger.info("Segunda filtragem concluída: %s linhas em %s", len(resultado), saida)
    return saida


def terceira_filtragem(config: PipelineConfig) -> Path:
    """Remove colunas técnicas e organiza os dados já enriquecidos."""

    logger = configurar_logging(config.path("terceira_filtragem.log"))
    entrada = config.path("segundaFiltragem.csv")
    saida = config.path("terceiraFiltragem.csv")
    if not entrada.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {entrada}")

    df = pd.read_csv(entrada, sep=config.separador, dtype=str, encoding=config.encoding_saida)
    col_porte_codigo = resolver_coluna(df, "Porte (código)", obrigatoria=False) or "Porte (código)"
    if col_porte_codigo in df.columns:
        porte_por_codigo = df[col_porte_codigo].map(limpar_texto).map(PORTE_MAP).fillna("Não informado")
    else:
        porte_por_codigo = "Não informado"

    if "Porte" not in df.columns:
        df["Porte"] = porte_por_codigo
    else:
        df["Porte"] = df["Porte"].fillna("").map(limpar_texto)
        df.loc[df["Porte"] == "", "Porte"] = porte_por_codigo

    col_natureza_codigo = resolver_coluna(df, "Natureza Jurídica (código)", obrigatoria=False)
    df.drop(columns=[col for col in [col_porte_codigo, col_natureza_codigo] if col and col in df.columns], inplace=True, errors="ignore")
    df = ordenar_colunas(df, ORDEM_FINAL)
    salvar_csv(df, saida, config.separador, config.encoding_saida)
    logger.info("Terceira filtragem concluída: %s linhas em %s", len(df), saida)
    return saida


def _traduzir_cnae_unico(codigo: str, mapa: dict[str, str]) -> str:
    codigo = limpar_texto(codigo)
    return mapa.get(codigo, codigo) if codigo else ""


def _traduzir_cnae_lista(codigos: str, mapa: dict[str, str]) -> str:
    codigos = limpar_texto(codigos)
    if not codigos:
        return ""
    descricoes = []
    for codigo in codigos.split(","):
        codigo = limpar_texto(codigo)
        if codigo:
            descricoes.append(mapa.get(codigo, codigo))
    return " | ".join(descricoes)


def quarta_filtragem(config: PipelineConfig) -> Path:
    """Adiciona descrição dos CNAEs e nomes de sócios."""

    logger = configurar_logging(config.path("quarta_filtragem.log"))
    entrada = config.path("terceiraFiltragem.csv")
    saida = config.path("quartaFiltragem.csv")
    if not entrada.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {entrada}")

    df = pd.read_csv(entrada, sep=config.separador, dtype=str, encoding=config.encoding_saida)
    col_cnpj = resolver_coluna(df, "CNPJ básico")
    df[col_cnpj] = df[col_cnpj].map(lambda value: zfill_texto(value, 8))

    col_socios = resolver_coluna(df, "Sócios", obrigatoria=False)
    if col_socios:
        df.rename(columns={col_socios: "Sócios"}, inplace=True)
        df["Sócios"] = df["Sócios"].fillna("").map(limpar_texto)
        df.loc[df["Sócios"] == "", "Sócios"] = "Sócio não informado"
    else:
        df["Sócios"] = "Sócio não informado"

    mapa_cnae = carregar_mapa_cnae(config)
    col_cnae_principal = resolver_coluna(df, "CNAE principal", obrigatoria=False)
    col_cnae_secundario = resolver_coluna(df, "CNAE secundário", obrigatoria=False)
    df["CNAE principal (descrição)"] = df[col_cnae_principal].map(lambda value: _traduzir_cnae_unico(value, mapa_cnae)) if col_cnae_principal else ""
    df["CNAE secundário (descrição)"] = (
        df[col_cnae_secundario].map(lambda value: _traduzir_cnae_lista(value, mapa_cnae)) if col_cnae_secundario else ""
    )

    cnpjs = set(df[col_cnpj].unique())
    arquivos = config.glob("socios", "*.SOCIOCSV")
    socios_dict: dict[str, set[str]] = defaultdict(set)

    if not arquivos:
        logger.warning("Nenhum arquivo .SOCIOCSV encontrado. Prosseguindo sem sócios.")
    for arquivo in arquivos:
        logger.info("Processando sócios: %s", arquivo)
        for chunk in pd.read_csv(
            arquivo,
            sep=config.separador,
            header=None,
            dtype=str,
            encoding=config.encoding_receita,
            chunksize=config.chunksize,
            low_memory=False,
        ):
            if chunk.shape[1] < 4:
                continue
            cnpj_basico = chunk[0].map(lambda value: zfill_texto(value, 8))
            mask = cnpj_basico.isin(cnpjs)
            if not mask.any():
                continue
            nomes = chunk.loc[mask, 3].map(limpar_texto)
            for cnpj, nome in zip(cnpj_basico[mask], nomes):
                if nome:
                    socios_dict[cnpj].add(nome)

    if socios_dict:
        socios = pd.Series({cnpj: " - ".join(sorted(nomes)) for cnpj, nomes in socios_dict.items()}, name="Sócios_novo")
        df = df.merge(socios, left_on=col_cnpj, right_index=True, how="left")
        df["Sócios"] = df["Sócios_novo"].combine_first(df["Sócios"])
        df.drop(columns=["Sócios_novo"], inplace=True)

    df = ordenar_colunas(df, ORDEM_FINAL)
    salvar_csv(df, saida, config.separador, config.encoding_saida)
    logger.info("Quarta filtragem concluída: %s linhas em %s", len(df), saida)
    return saida


def criar_csv_final(config: PipelineConfig) -> Path:
    """Gera o CSV final com nomes de colunas esperados pelo App de Processos de Vendas."""

    logger = configurar_logging(config.path("criar_csv_final.log"))
    entrada = config.path("quartaFiltragem.csv")
    saida = config.path(config.arquivo_final)
    if not entrada.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {entrada}")

    df = pd.read_csv(entrada, sep=config.separador, dtype=str, encoding=config.encoding_saida)

    renomes = {}
    col_cnae_principal_desc = resolver_coluna(df, "CNAE principal (descrição)", obrigatoria=False)
    col_cnae_secundario_desc = resolver_coluna(df, "CNAE secundário (descrição)", obrigatoria=False)
    if col_cnae_principal_desc:
        renomes[col_cnae_principal_desc] = "Descrição CNAE principal"
    if col_cnae_secundario_desc:
        renomes[col_cnae_secundario_desc] = "Descrição CNAE secundário"
    if renomes:
        df.rename(columns=renomes, inplace=True)

    for nome_final, candidatos in {
        "CNPJ básico": ("CNPJ básico", "CNPJ bÃ¡sico"),
        "Situação cadastral": ("Situação cadastral", "SituaÃ§Ã£o cadastral"),
        "CNAE secundário": ("CNAE secundário", "CNAE secundÃ¡rio"),
        "Razão Social": ("Razão Social", "RazÃ£o Social"),
        "Natureza Jurídica": ("Natureza Jurídica", "Natureza JurÃ­dica"),
        "Sócios": ("Sócios", "SÃ³cios"),
        "Data de Início": ("Data de Início", "Data de InÃ­cio"),
    }.items():
        for candidato in candidatos:
            if candidato in df.columns and candidato != nome_final:
                df.rename(columns={candidato: nome_final}, inplace=True)
                break

    df = ordenar_colunas(df, ORDEM_FINAL)
    salvar_csv(df, saida, config.separador, config.encoding_saida)
    logger.info("CSV final gerado: %s linhas em %s", len(df), saida)
    return saida


def gerar_cnaes(config: PipelineConfig) -> Path:
    configurar_logging(config.path("gerar_cnaes.log"))
    return gerar_cnaes_arquivo(config)


def rodar_pipeline(config: PipelineConfig, gerar_cnae: bool = False) -> Path:
    """Executa o pipeline completo na ordem correta."""

    if gerar_cnae:
        gerar_cnaes(config)
    primeira_filtragem(config)
    segunda_filtragem(config)
    terceira_filtragem(config)
    quarta_filtragem(config)
    return criar_csv_final(config)
