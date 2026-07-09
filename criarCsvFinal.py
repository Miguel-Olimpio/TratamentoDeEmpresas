"""Atalho para gerar o csvFinal.csv a partir da quarta filtragem."""

from pathlib import Path

from cnpj_pipeline import PipelineConfig, criar_csv_final


if __name__ == "__main__":
    criar_csv_final(PipelineConfig(base_dir=Path(__file__).resolve().parent))
