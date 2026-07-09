"""Configuração central do pipeline de CNPJ.

O objetivo deste arquivo é concentrar caminhos, filtros e parâmetros de
execução. Assim o pipeline deixa de depender de valores fixos espalhados nos
scripts, como o filtro de UF em Minas Gerais.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path


def project_root() -> Path:
    """Retorna a pasta raiz do projeto."""

    return Path(__file__).resolve().parents[1]


def _normalize_tuple(values: tuple[str, ...] | list[str] | str | None) -> tuple[str, ...]:
    if not values:
        return tuple()
    if isinstance(values, str):
        values = values.split(",")
    return tuple(str(value).strip() for value in values if str(value).strip())


@dataclass(slots=True)
class PipelineConfig:
    """Parâmetros usados por todas as etapas do pipeline."""

    base_dir: Path = field(default_factory=project_root)
    ufs: tuple[str, ...] = ("MG",)
    situacoes: tuple[str, ...] = ("02",)
    municipios: tuple[str, ...] = tuple()
    municipios_codigos: tuple[str, ...] = tuple()
    cnaes: tuple[str, ...] = tuple()
    chunksize: int = 200_000
    separador: str = ";"
    encoding_receita: str = "latin1"
    encoding_saida: str = "utf-8-sig"
    arquivo_final: str = "csvFinal.csv"

    def __post_init__(self) -> None:
        self.base_dir = Path(self.base_dir)
        self.ufs = tuple(uf.strip().upper() for uf in _normalize_tuple(self.ufs))
        self.situacoes = tuple(s.strip().zfill(2) for s in _normalize_tuple(self.situacoes))
        self.municipios = tuple(m.strip() for m in _normalize_tuple(self.municipios))
        self.municipios_codigos = tuple(m.strip().zfill(4) for m in _normalize_tuple(self.municipios_codigos))
        self.cnaes = tuple(_digits(value) for value in _normalize_tuple(self.cnaes) if _digits(value))

    @property
    def todas_ufs(self) -> bool:
        return not self.ufs or any(uf in {"TODAS", "ALL", "*"} for uf in self.ufs)

    def path(self, *parts: str) -> Path:
        return self.base_dir.joinpath(*parts)

    def glob(self, pasta: str, padrao: str) -> list[Path]:
        return sorted(self.path(pasta).glob(padrao))

    @classmethod
    def from_json(cls, path: str | Path) -> "PipelineConfig":
        config_path = Path(path)
        data = json.loads(config_path.read_text(encoding="utf-8"))
        if "base_dir" not in data:
            data["base_dir"] = config_path.parent
        return cls(**data)


def _digits(value: object) -> str:
    return "".join(ch for ch in str(value) if ch.isdigit())
