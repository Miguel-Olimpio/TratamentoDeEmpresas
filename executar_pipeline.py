"""Comando principal do pipeline.

Exemplos:

    python executar_pipeline.py
    python executar_pipeline.py --uf SP
    python executar_pipeline.py --uf MG,SP --municipio "Juiz de Fora"
    python executar_pipeline.py --todas-ufs
"""

from cnpj_pipeline.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
