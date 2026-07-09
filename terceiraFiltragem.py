"""Atalho para executar apenas a terceira filtragem."""

from pathlib import Path

from cnpj_pipeline import PipelineConfig, terceira_filtragem


if __name__ == "__main__":
    terceira_filtragem(PipelineConfig(base_dir=Path(__file__).resolve().parent))
