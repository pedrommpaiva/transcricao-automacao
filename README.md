# Automação de transcrição judicial

Scripts de apoio ao trabalho de transcrição e revisão de diligências judiciais em português europeu: transcrição automática de áudio, verificação linguística assistida e análise de documentos `.docx`.

O ponto de partida é um ofício concreto — transcrever e rever depoimentos gravados em tribunal — e não um problema abstrato de processamento de texto. As decisões refletem isso: os scripts trabalham sobre `.docx` porque é o formato em que o trabalho é entregue, tratam os *timestamps* `HH:MM:SS` como fronteiras estruturais porque é assim que uma transcrição é lida, e assumem português europeu em todo o lado.

## O que está aqui

### `transcricao/`

| Script | Função |
|---|---|
| `transcrever_por_blocos.py` | Transcrição com `faster-whisper`, dividindo o áudio em blocos via `ffmpeg`. Para ficheiros longos, que não cabem em memória de uma vez. |
| `transcrever_whisper_simples.py` | Versão mínima: um ficheiro, modelo `large-v2` em CPU, barra de progresso. |
| `contar_duracao_audios.py` | Soma a duração dos áudios de uma pasta — para orçamentar tempo de trabalho. |

### `revisao/`

| Script | Função |
|---|---|
| `verificacao_languagetool.py` | Verificação via API do LanguageTool sobre o corpo do documento, com relatório por parágrafo. O maior do conjunto. |
| `revisor_languagetool.py` | Variante mais curta, saída em texto. |
| `extrair_alteracoes_registadas.py` | Extrai alterações registadas (*track changes*) de todos os `.docx` de uma pasta, agrupadas, ignorando o cabeçalho e sem atravessar fronteiras de *timestamp*. Serve para perceber que tipos de erro se repetem. |
| `concordancia.py` | Deteção de discordâncias artigo–substantivo em género e número. |
| `conjuncao_mas.py` | Sinaliza ocorrências de «mas» sem pontuação antecedente. |
| `perguntas_duplas_nltk.py` / `perguntas_duplas_spacy.py` | Deteção de perguntas encadeadas no mesmo parágrafo, em duas implementações. |

### `analise/`

| Script | Função |
|---|---|
| `intervenientes_repetidos.py` | Deteta intervenções consecutivas atribuídas ao mesmo interveniente — sintoma de erro de marcação. |
| `time_stamping.py` | Extrai e valida a sequência de *timestamps*. |
| `headings3.py` | Inventaria os títulos de nível 3, que estruturam a transcrição. |
| `word_count.py`, `word_frequency.py`, `contagem_total_palavras.py` | Contagens e frequências, com lista de palavras vazias em português. |
| `wordsequences.py` | Sequências de palavras recorrentes — base para propor atalhos de teclado. |
| `arvore_pastas.py`, `arvore_pastas_v2.py` | Inventário de árvores de pastas de trabalho. |

## Dados

**Este repositório não contém transcrições, áudios nem qualquer material de processos.** Os scripts esperam ficheiros que não estão aqui e referem-se a eles por nomes genéricos (`exemplo.docx`, `exemplo.wav`). O material de origem está sujeito a sigilo profissional e não é publicável.

## Dependências

`python-docx`, `faster-whisper`, `pandas`, `openpyxl`, `spacy` (modelo `pt_core_news_sm`), `nltk`, `requests`, `tqdm`. O `ffmpeg` tem de estar no PATH.

## Limitações

São ferramentas de uso pessoal, escritas ao longo do tempo para resolver problemas à medida que apareciam. Não há suíte de testes, a configuração está frequentemente no topo do ficheiro em vez de em argumentos de linha de comando, e há sobreposição entre scripts. Ficam como estão, com essa ressalva à vista, em vez de serem apresentados como algo mais acabado do que são.
## Authorship

These repositories are built by AI systems under my direction. I do not write the code.

What I bring is the domain — judicial transcription, Portuguese public-contracting data, archival sources — the formulation of the problem, and the verification of the output against the sources it claims to describe.

I publish them because the methods are worth showing and because the results are checkable. Read them as documented working practice, not as a portfolio of software engineering.
