# renomeia-nf

[English](README.md) | Português brasileiro

Renomeia PDFs de notas fiscais brasileiras (NF-e e NFS-e) e boletos usando
o conteúdo textual. Requer Python 3.9 ou superior. A única dependência em
execução é `pypdf`. O processamento é local: sem chamadas de rede, telemetria
ou IA durante a execução.

O modo de simulação (dry run) é o padrão: os arquivos só mudam com `--apply`.
Esta saída foi copiada de uma execução real em modo de simulação sobre um PDF
sintético gerado com ReportLab, contendo apenas dados fictícios:

```text
synthetic-readme.pdf -> 2026-10-18_NFe_000123_EMPRESA-EXEMPLO.pdf
1 planned, 0 renamed, 0 unchanged, 0 skipped
```

## Instalação

Com Python e Git instalados:

```sh
pip install git+https://github.com/Marcello00921/renomeia-nf
```

## Uso

```sh
renomeia-nf invoice.pdf
renomeia-nf "folder with PDFs" other.pdf
renomeia-nf invoices --recursive
renomeia-nf invoices --apply
renomeia-nf invoices --recursive --apply --json
renomeia-nf --help
```

| Argumento ou opção | Comportamento |
| --- | --- |
| `PATH [PATH ...]` | Um ou mais arquivos PDF ou pastas. Por padrão, inclui apenas os PDFs diretamente nas pastas. Use aspas em caminhos com espaços. |
| `--recursive` | Pesquisa também nas subpastas. |
| `--apply` | Aplica as renomeações planejadas na pasta de cada arquivo de origem. Sem esta opção, apenas mostra o plano. |
| `--json` | Mostra JSON com `dry_run`, `files` e `summary`. Cada arquivo tem `old`, `new`, `status` e um `reason` quando ignorado. |
| `-h`, `--help` | Mostra a ajuda e encerra. |

O resumo conta arquivos planejados (`planned`), renomeados (`renamed`),
inalterados (`unchanged`) e ignorados (`skipped`). Um arquivo que já tem o
nome correto fica como `unchanged`. PDFs ilegíveis, malformados, criptografados
que não possam ser lidos, tipos de documento não reconhecidos e links simbólicos
são ignorados com uma justificativa. Digitalizações contendo apenas imagens
são ignoradas com uma mensagem explicando a necessidade de OCR; a ferramenta
não executa OCR. Pastas fornecidas como entrada que sejam links simbólicos
são rejeitadas.

## Regras de nomenclatura

```text
<date>_<kind>_<number>_<ISSUER>.pdf
```

- Os tipos são `NFe`, `NFSe` e `Boleto`, reconhecidos pelos rótulos do documento
  ou, para boletos, por uma linha digitável de 47 dígitos ou pelos rótulos de
  beneficiário e vencimento.
- As datas usam `YYYY-MM-DD`: emissão para notas fiscais e vencimento para
  boletos. Datas com rótulo aceitam `DD/MM/YYYY` ou `YYYY-MM-DD`. Datas ausentes
  ou inválidas viram `SEM-DATA`; outras datas não são presumidas.
- Números de notas têm os pontos de agrupamento removidos e recebem zeros à
  esquerda até pelo menos seis dígitos. Boletos usam os dígitos de `Nosso Número`;
  na ausência, podem usar um valor explicitamente rotulado ou um único valor
  monetário explícito, por exemplo `R$1234,56`. Caso contrário, usam `SEM-NUMERO`.
- O emitente vem de rótulos como `Razão Social`, `Prestador de Serviços`,
  `Emitente` ou `Beneficiário`. Os acentos são removidos, as letras ficam
  maiúsculas, sufixos jurídicos comuns no final (`LTDA`, `ME`, `EIRELI`, `S/A`,
  `SA`) são removidos e sequências de caracteres não alfanuméricos viram hífens.
  O emitente é limitado a 40 caracteres. Na ausência, usa `SEM-EMITENTE`.
- A extração do CNPJ não exige dígitos verificadores válidos; o CNPJ não entra no nome do arquivo.
- Os nomes são ASCII, válidos no Windows, sem caracteres proibidos nem pontos
  ou espaços finais, e têm no máximo 120 caracteres incluindo `.pdf`. Números
  longos são truncados para caber.
- Destinos existentes nunca são sobrescritos. Colisões recebem `_2`, `_3` e
  assim por diante, mantendo o limite de 120 caracteres, inclusive em colisões
  dentro do mesmo lote.
- A aplicação cria um hard link e depois remove o nome de origem. Sistemas de
  arquivos sem suporte a hard links falham com segurança e informam o arquivo
  como ignorado.

## Códigos de saída

| Código | Significado |
| --- | --- |
| `0` | Concluído sem arquivos ignorados, inclusive simulações e pastas vazias. |
| `1` | Pelo menos um arquivo ou pasta foi ignorado ou uma renomeação falhou; outros arquivos podem ter sido processados com sucesso. |
| `2` | Argumentos de linha de comando ou caminhos de entrada inválidos. |

## Testes

Em uma cópia local do repositório, instale as dependências de teste:

```sh
pip install -e ".[test]"
python -m pytest -q
```

De outra pasta, informe o caminho do repositório (use aspas se necessário):

```sh
python -m pytest -q /path/to/renomeia-nf
```

Por exemplo, a partir da pasta pai:

```sh
python -m pytest -q renomeia-nf
```

Os testes geram PDFs sintéticos com ReportLab e usam as pastas temporárias
padrão de `tmp_path` do pytest. Um workflow do GitHub Actions para Ubuntu e Windows
com Python 3.9 e 3.12 está em `ci/tests.yml`; mova para `.github/workflows/`
para ativar.

## Feito com o Codex

Este repositório foi escrito pelo [Codex CLI](https://github.com/openai/codex)
(`codex exec`, sandbox `workspace-write`, logado com um plano do ChatGPT), em
três pedidos. Nada é gerado em execução: a ferramenta não usa IA.

- [AGENTS.md](AGENTS.md) é o roteiro que o Codex leu em toda rodada: simulação
  por padrão, nunca sobrescrever, sem rede, só `pypdf`, dados de teste
  sintéticos, nomes válidos no Windows.
- [docs/prompts.md](docs/prompts.md) traz os três pedidos, na íntegra (em inglês).

O que foi conferido e ajustado fora do Codex. Para ficar claro: a revisão, o
arquivo de testes extra e esta seção foram feitos com um segundo agente de
programação (Claude Code), não pelo Codex e não à mão:

1. **Testes que só passavam numa pasta.** O Codex disse 74 testes passando.
   Rodados de outra pasta, os 74 falharam (`ModuleNotFoundError`), e um
   `--basetemp` criava pasta temporária onde o pytest fosse chamado. O pedido 2
   consertou a configuração.
2. **Um parser que lia a parte errada.** Lendo o código, a revisão suspeitou do layout
   comum de NFS-e (cabeçalho `PRESTADOR DE SERVICOS` e `Razao Social:` na linha
   de baixo). A revisão escreveu [tests/test_layouts.py](tests/test_layouts.py): 3
   de 3 falharam. O emitente saía vazio, o número do RPS ganhava do número da nota
   e o tomador virava emitente. O pedido 3 deu ao Codex esses testes e a regra
   "conserte o parser, não os testes"; o hash do arquivo foi conferido depois.
   Agora passam 105 testes.
3. **Arrumação.** O Codex deixou um arquivo de notas próprio (`WORK_STATE.md`);
   o pedido 2 o removeu. Duas frases deste README foram cortadas e esta seção, escrita.

Todo número acima foi medido na rodada, não tirado do resumo do próprio Codex.

## Licença

MIT; veja [LICENSE](LICENSE).
