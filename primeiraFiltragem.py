"""Atalho para executar apenas a primeira filtragem.

Para filtros personalizados, prefira:

    python executar_pipeline.py --etapa primeira --uf SP
"""

from pathlib import Path

from cnpj_pipeline import PipelineConfig, primeira_filtragem


if __name__ == "__main__":
    primeira_filtragem(PipelineConfig(base_dir=Path(__file__).resolve().parent))
