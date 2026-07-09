# TratamentoDeEmpresas

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## IDEALIZAÇÃO DO PROJETO

O **TratamentoDeEmpresas** foi desenvolvido para transformar as bases públicas de CNPJ em uma tabela final simples, organizada e pronta para uso no App de Processos de Vendas.

As bases originais da Receita Federal são grandes, divididas em vários arquivos e exigem cruzamentos entre tabelas de estabelecimentos, empresas, municípios, sócios e CNAEs. Este projeto automatiza esse tratamento e gera o arquivo:

```text
csvFinal.csv
```

Esse CSV é utilizado no app de Processos de Vendas para localizar empresas por filtros como CNPJ, razão social, nome fantasia, município, CEP e CNAE.

> **Versão demo:** esta versão pública demonstra a estrutura do tratamento de dados. As bases originais baixadas do governo e os CSVs gerados não são enviados ao GitHub por serem arquivos grandes e por poderem mudar conforme a data de atualização da Receita.

## O QUE O APP FAZ

- Lê bases públicas de CNPJ.
- Filtra empresas por UF.
- Filtra por município.
- Filtra por CNAE principal ou secundário.
- Filtra por situação cadastral.
- Mantém empresas ativas por padrão.
- Monta CNPJ completo.
- Monta endereço completo.
- Formata telefones.
- Cruza razão social, porte, capital social e natureza jurídica.
- Adiciona sócios.
- Adiciona descrição do CNAE principal e secundário.
- Gera `csvFinal.csv` em formato compatível com Excel e com o App de Processos de Vendas.

## LAYOUT E MODO DE USAR

### 1. Baixe as bases públicas

Acesse o site:

[https://dados-abertos-rf-cnpj.casadosdados.com.br/arquivos/](https://dados-abertos-rf-cnpj.casadosdados.com.br/arquivos/)

Nesse site ficam disponíveis os arquivos públicos de CNPJ separados por categorias.

![imageTratamento1](https://github.com/Miguel-Olimpio/TratamentoDeEmpresas/assets/107503116/imageTratamento1)

### 2. Baixe os arquivos necessários

Para o pipeline funcionar, baixe principalmente os arquivos referentes a:

- **Estabelecimentos**
- **Empresas**
- **Sócios**
- **Municípios**

As bases costumam vir compactadas em arquivos `.zip`.

![imageTratamento2](https://github.com/Miguel-Olimpio/TratamentoDeEmpresas/assets/107503116/imageTratamento2)

### 3. Extraia os arquivos nas pastas corretas

Depois de baixar, extraia os arquivos para as pastas correspondentes dentro do projeto.

Estrutura esperada:

```text
TratamentoDeEmpresas/
  estabelecimentos/
    K3241.K03200Y0.D50614.ESTABELE
    K3241.K03200Y1.D50614.ESTABELE
    ...

  empresas/
    K3241.K03200Y0.D50614.EMPRECSV
    K3241.K03200Y1.D50614.EMPRECSV
    ...

  socios/
    K3241.K03200Y0.D50614.SOCIOCSV
    K3241.K03200Y1.D50614.SOCIOCSV
    ...

  municipios/
    F.K03200$Z.D50614.MUNICCSV
```

![imageTratamento3](https://github.com/Miguel-Olimpio/TratamentoDeEmpresas/assets/107503116/imageTratamento3)

### 4. Verifique se os arquivos estão no lugar certo

Antes de processar a base completa, rode:

```bash
python executar_pipeline.py --diagnostico
```

Esse comando verifica se as pastas e arquivos principais foram encontrados.

![imageTratamento4](https://github.com/Miguel-Olimpio/TratamentoDeEmpresas/assets/107503116/imageTratamento4)

### 5. Gere a base final

Para gerar a base padrão de Minas Gerais com empresas ativas:

```bash
python executar_pipeline.py
```

O arquivo final será gerado como:

```text
csvFinal.csv
```

![imageTratamento5](https://github.com/Miguel-Olimpio/TratamentoDeEmpresas/assets/107503116/imageTratamento5)

## FILTROS DISPONÍVEIS

### Filtrar por UF

```bash
python executar_pipeline.py --uf SP
```

Mais de uma UF:

```bash
python executar_pipeline.py --uf MG,SP,RJ
```

Todas as UFs:

```bash
python executar_pipeline.py --todas-ufs
```

### Filtrar por município

```bash
python executar_pipeline.py --uf MG --municipio "Juiz de Fora"
```

Por código de município da Receita:

```bash
python executar_pipeline.py --uf MG --municipio-codigo 4733
```

### Filtrar por CNAE

O CNAE pode ser informado com ou sem pontuação.

```bash
python executar_pipeline.py --uf MG --cnae 5611-2/01
```

Mais de um CNAE:

```bash
python executar_pipeline.py --uf MG --cnae 5611201,4721102
```

## CNAE

O projeto utiliza `cnaes.csv` para traduzir códigos CNAE em descrições.

Para gerar ou atualizar esse arquivo:

```bash
python executar_pipeline.py --somente-cnaes
```

Também é possível gerar CNAEs antes do pipeline completo:

```bash
python executar_pipeline.py --gerar-cnaes
```

## EXECUTAR ETAPAS SEPARADAS

Os scripts antigos foram mantidos como atalhos:

```bash
python primeiraFiltragem.py
python segundaFiltragem.py
python terceiraFiltragem.py
python quartaFiltragem.py
python criarCsvFinal.py
```

Também é possível executar uma etapa pelo comando principal:

```bash
python executar_pipeline.py --etapa primeira --uf SP
python executar_pipeline.py --etapa final
```

## CONFIGURAÇÃO POR JSON

Exemplo de configuração:

```json
{
  "ufs": ["MG"],
  "situacoes": ["02"],
  "municipios": ["Juiz de Fora"],
  "municipios_codigos": [],
  "cnaes": ["5611201"],
  "chunksize": 200000,
  "arquivo_final": "csvFinal.csv"
}
```

Uso:

```bash
python executar_pipeline.py --config config_exemplo.json
```

## ARQUIVO FINAL

O `csvFinal.csv` possui colunas como:

- CNPJ básico
- CNPJ completo
- Nome fantasia
- Situação cadastral
- Endereço completo
- UF
- Município
- Código Município
- CNAE principal
- Descrição CNAE principal
- CNAE secundário
- Descrição CNAE secundário
- CEP
- Telefone 1
- Telefone 2
- E-mail
- Razão Social
- Capital Social
- Porte
- Natureza Jurídica
- Sócios
- Data de Início

## TECNOLOGIAS UTILIZADAS

## Back end

- Python
- pandas
- requests
- xlrd

## Testes

- pytest

## COMO EXECUTAR O PROJETO

Pré-requisitos:

- Python 3.10 ou superior.

```bash
# clonar repositório
git clone https://github.com/Miguel-Olimpio/TratamentoDeEmpresas.git

# entrar na pasta
cd TratamentoDeEmpresas

# criar ambiente virtual opcional
python -m venv .venv

# ativar ambiente virtual no Windows
.venv\Scripts\activate

# instalar dependências
pip install -r requirements.txt

# verificar estrutura dos arquivos baixados
python executar_pipeline.py --diagnostico

# executar pipeline padrão
python executar_pipeline.py
```

## TESTES

Para rodar os testes:

```bash
python -m pytest tests -q
```

## OBSERVAÇÕES SOBRE ARQUIVOS GRANDES

O repositório não inclui:

- bases baixadas da Receita Federal;
- arquivos `.zip`;
- arquivos `.xls` ou `.xlsx`;
- `csvFinal.csv`;
- CSVs intermediários;
- logs de processamento.

Esses arquivos devem ser baixados ou gerados localmente.

## ESTRUTURA DO PROJETO

```text
cnpj_pipeline/
  cli.py
  cnae.py
  config.py
  constants.py
  diagnostics.py
  steps.py
  utils.py
executar_pipeline.py
primeiraFiltragem.py
segundaFiltragem.py
terceiraFiltragem.py
quartaFiltragem.py
criarCsvFinal.py
gerarCnaes.py
tests/
requirements.txt
config_exemplo.json
```

## AUTOR

Miguel Olimpio de Paula Netto

## LICENÇA

Este projeto está sob licença MIT.
