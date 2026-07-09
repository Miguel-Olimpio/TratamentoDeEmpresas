"""Atalho para executar apenas a quarta filtragem."""

from pathlib import Path

from cnpj_pipeline import PipelineConfig, quarta_filtragem


if __name__ == "__main__":
    quarta_filtragem(PipelineConfig(base_dir=Path(__file__).resolve().parent))
