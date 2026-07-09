"""Atalho para gerar/atualizar cnaes.csv a partir do XLS oficial do IBGE."""

from pathlib import Path

from cnpj_pipeline import PipelineConfig, gerar_cnaes


if __name__ == "__main__":
    gerar_cnaes(PipelineConfig(base_dir=Path(__file__).resolve().parent))
