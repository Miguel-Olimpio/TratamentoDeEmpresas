"""Atalho para executar apenas a segunda filtragem."""

from pathlib import Path

from cnpj_pipeline import PipelineConfig, segunda_filtragem


if __name__ == "__main__":
    segunda_filtragem(PipelineConfig(base_dir=Path(__file__).resolve().parent))
