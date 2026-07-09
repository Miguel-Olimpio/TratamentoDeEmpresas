"""Interface de linha de comando do pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

from .config import PipelineConfig, project_root
from .diagnostics import diagnosticar, diagnostico_tem_erro, formatar_diagnostico
from .steps import (
    criar_csv_final,
    gerar_cnaes,
    primeira_filtragem,
    quarta_filtragem,
    rodar_pipeline,
    segunda_filtragem,
    terceira_filtragem,
)


def _split(values: list[str] | None) -> tuple[str, ...]:
    if not values:
        return tuple()
    items: list[str] = []
    for value in values:
        items.extend(part.strip() for part in value.split(",") if part.strip())
    return tuple(items)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Gera a base csvFinal.csv a partir dos dados públicos de CNPJ da Receita Federal.",
    )
    parser.add_argument("--base-dir", default=str(project_root()), help="Pasta onde estão as bases baixadas da Receita.")
    parser.add_argument("--config", help="Arquivo JSON com configurações do pipeline.")
    parser.add_argument("--uf", action="append", help="UF a filtrar. Aceita repetição ou lista separada por vírgula. Ex.: --uf MG,SP")
    parser.add_argument("--todas-ufs", action="store_true", help="Não filtra por UF.")
    parser.add_argument(
        "--situacao",
        action="append",
        help="Código de situação cadastral. Padrão: 02 (ativa). Ex.: --situacao 02,03",
    )
    parser.add_argument("--municipio", action="append", help="Nome de município a filtrar. Opcional.")
    parser.add_argument("--municipio-codigo", action="append", help="Código de município da Receita a filtrar. Opcional.")
    parser.add_argument("--cnae", action="append", help="CNAE a filtrar. Aceita código com ou sem pontuação.")
    parser.add_argument("--chunksize", type=int, default=200_000, help="Quantidade de linhas por bloco de leitura.")
    parser.add_argument("--saida-final", default="csvFinal.csv", help="Nome do arquivo final gerado.")
    parser.add_argument("--gerar-cnaes", action="store_true", help="Gera/atualiza cnaes.csv antes da quarta filtragem.")
    parser.add_argument("--somente-cnaes", action="store_true", help="Apenas gera cnaes.csv e encerra.")
    parser.add_argument("--diagnostico", action="store_true", help="Verifica arquivos e pastas necessários sem processar a base.")
    parser.add_argument("--ignorar-diagnostico", action="store_true", help="Executa mesmo quando o diagnóstico encontrar pendências.")
    parser.add_argument(
        "--etapa",
        choices=["todas", "primeira", "segunda", "terceira", "quarta", "final"],
        default="todas",
        help="Permite executar apenas uma etapa do pipeline.",
    )
    return parser


def config_from_args(args: argparse.Namespace) -> PipelineConfig:
    if args.config:
        config = PipelineConfig.from_json(args.config)
    else:
        config = PipelineConfig(
            base_dir=Path(args.base_dir),
            ufs=("TODAS",) if args.todas_ufs else (_split(args.uf) or ("MG",)),
            situacoes=_split(args.situacao) or ("02",),
            municipios=_split(args.municipio),
            municipios_codigos=_split(args.municipio_codigo),
            cnaes=_split(args.cnae),
            chunksize=args.chunksize,
            arquivo_final=args.saida_final,
        )
    return config


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = config_from_args(args)

    checks = diagnosticar(config)
    if args.diagnostico:
        print(formatar_diagnostico(checks))
        return 1 if diagnostico_tem_erro(checks) else 0

    if not args.ignorar_diagnostico and not args.somente_cnaes and diagnostico_tem_erro(checks):
        print(formatar_diagnostico(checks))
        print("\nCorrija os itens marcados como FALTA ou use --ignorar-diagnostico se souber o que está fazendo.")
        return 1

    try:
        if args.somente_cnaes:
            gerar_cnaes(config)
            return 0

        if args.etapa == "primeira":
            primeira_filtragem(config)
        elif args.etapa == "segunda":
            segunda_filtragem(config)
        elif args.etapa == "terceira":
            terceira_filtragem(config)
        elif args.etapa == "quarta":
            if args.gerar_cnaes:
                gerar_cnaes(config)
            quarta_filtragem(config)
        elif args.etapa == "final":
            criar_csv_final(config)
        else:
            rodar_pipeline(config, gerar_cnae=args.gerar_cnaes)
    except Exception as exc:
        print(f"Erro ao executar pipeline: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
