"""Diagnóstico dos arquivos necessários para executar o pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from .config import PipelineConfig


@dataclass(frozen=True, slots=True)
class DiagnosticItem:
    nome: str
    ok: bool
    detalhe: str


def diagnosticar(config: PipelineConfig) -> list[DiagnosticItem]:
    """Verifica se os principais insumos estão disponíveis."""

    checks: list[DiagnosticItem] = []

    checks.append(
        DiagnosticItem(
            "Pasta base",
            config.base_dir.exists(),
            str(config.base_dir),
        )
    )

    municipios = config.path("municipios", "F.K03200$Z.D50614.MUNICCSV")
    checks.append(
        DiagnosticItem(
            "Municípios",
            municipios.exists(),
            str(municipios),
        )
    )

    estabelecimentos = config.glob("estabelecimentos", "*.ESTABELE")
    checks.append(
        DiagnosticItem(
            "Estabelecimentos",
            bool(estabelecimentos),
            f"{len(estabelecimentos)} arquivo(s) .ESTABELE encontrados",
        )
    )

    empresas = config.glob("empresas", "*.EMPRECSV")
    checks.append(
        DiagnosticItem(
            "Empresas",
            bool(empresas),
            f"{len(empresas)} arquivo(s) .EMPRECSV encontrados",
        )
    )

    socios = config.glob("socios", "*.SOCIOCSV")
    checks.append(
        DiagnosticItem(
            "Sócios",
            bool(socios),
            f"{len(socios)} arquivo(s) .SOCIOCSV encontrados; etapa pode rodar sem sócios",
        )
    )

    cnaes_csv = config.path("cnaes.csv")
    cnaes_xls = config.path("CNAE20_Subclasses_EstruturaDetalhada.xls")
    checks.append(
        DiagnosticItem(
            "CNAE",
            cnaes_csv.exists() or cnaes_xls.exists(),
            f"cnaes.csv: {cnaes_csv.exists()} | XLS IBGE: {cnaes_xls.exists()}",
        )
    )

    return checks


def diagnostico_tem_erro(checks: list[DiagnosticItem]) -> bool:
    obrigatorios = {"Pasta base", "Municípios", "Estabelecimentos", "Empresas"}
    return any(item.nome in obrigatorios and not item.ok for item in checks)


def formatar_diagnostico(checks: list[DiagnosticItem]) -> str:
    linhas = ["Diagnóstico do ambiente:"]
    for item in checks:
        status = "OK" if item.ok else "FALTA"
        linhas.append(f"- [{status}] {item.nome}: {item.detalhe}")
    return "\n".join(linhas)
