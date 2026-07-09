Gerador csvFinal para o App de Processos de Vendas

Documentacao principal:
README.md

Comando padrao:
python executar_pipeline.py

Exemplos:
python executar_pipeline.py --uf MG
python executar_pipeline.py --uf SP
python executar_pipeline.py --uf MG,SP
python executar_pipeline.py --todas-ufs
python executar_pipeline.py --uf MG --municipio "Juiz de Fora"
python executar_pipeline.py --uf MG --cnae 5611201
python executar_pipeline.py --diagnostico

Por padrao, o pipeline filtra empresas ativas da UF MG.
Para alterar o estado, use o parametro --uf.
