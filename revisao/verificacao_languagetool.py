import sys
import json
import urllib.parse
import urllib.request
import re
from docx import Document
import spacy

LT_URL = "http://127.0.0.1:8010/v2/check"
LANG = "pt-PT"

# Palavras a excluir das verificações (case-insensitive)
PALAVRAS_EXCLUIR = [
    "BA",
    "Glass",
    "contramoldes",
    "JMP",
    "Rios",
    "Mego",
    "Gromicho",
    "Cushman",
    "Kone",
]

# Abreviaturas de tratamento (versões COM e SEM ponto)
ABREVIATURAS_TRATAMENTO = [
    "Sr.", "Sr", "Sra.", "Sra", "Sr.ª", 
    "Dr.", "Dr", "Dra.", "Dra", "Dra.ª",
    "Eng.", "Eng", "Eng.ª", "Engª", 
    "Arq.", "Arq", "Arq.ª", "Arqª",
    "Prof.", "Prof", "Prof.ª", "Profª"
]

# Carregar modelo spaCy para português
try:
    nlp = spacy.load("pt_core_news_sm")
except OSError:
    print("AVISO: Modelo spaCy 'pt_core_news_sm' não encontrado.")
    print("Instale com: python -m spacy download pt_core_news_sm")
    nlp = None

# Regras desativadas (falsos positivos para transcrições orais)
DISABLED_RULES = [
    "DATE_NEW_YEAR",
    "ESTAR_A_VERB-INFINITIVE",
    "SPACE_AFTER_PUNCTUATION",
    "PT_WORDINESS_REPLACE_O_QUE_É_QUE",
    "PT_WORDINESS_REPLACE_COMO_É_QUE",
    "COLOQUIALISMOS_PT_PT",
    "PT_WORDINESS_REPLACE_DE_VEZ_EM_QUANDO",
    "PORTUGUESE_WORD_REPEAT_BEGINNING_RULE",
    "WORDINESS_REPLACE_NA_ALTURA_EM_QUE",
    "PT_WORDINESS_REPLACE_MUITO_BOM",
    "PT_WORDINESS_REPLACE_A_MAIOR_PARTE",
    "DEPOIS_DE_APÓS",
    "EM_RELAÇÃO_RELATIVAMENTE_PT_PT",
    "PT_WORDINESS_REPLACE_NA_MEDIDA_EM_QUE",
    "PT_CLICHE_REPLACE_COMO_UM_TODO",
    "AVOID_GERUND",
    "HÁ-ATRÁS",
    "COLOCACAO_PRONOMINAL_COM_ATRATOR_SIMPLES",
    "REMOVER_EU_NÓS",
    "PT_REDUNDANCY_REPLACE_UMA_OUTRA",
    "PT_WORDINESS_REPLACE_EM_CONFORMIDADE_COM",
    "CLICHE_27_ABRIR",
    "PT_BARBARISMS_REPLACE_E_MAIL",
    "PT_BARBARISMS_REPLACE_MAIL",
    "PT_BARBARISMS_REPLACE_MAILS",
]

def should_exclude_match(text_fragment):
    """Verifica se o trecho contém palavras da lista de exclusão (palavras individuais)."""
    words = text_fragment.split()
    
    for word in words:
        word_clean = word.strip('.,;:!?()[]{}\"\'').lower()
        for palavra_excluir in PALAVRAS_EXCLUIR:
            if palavra_excluir.lower() == word_clean:
                return True
    return False


def is_abreviatura_tratamento(token_text):
    """Verifica se o token é uma abreviatura de tratamento (Sr., Dra., etc.)."""
    return token_text in ABREVIATURAS_TRATAMENTO


def detect_custom_patterns(text, paragraphs):
    """Deteta padrões customizados no texto.
    
    Args:
        text: Texto completo (para regras que trabalham sobre tudo)
        paragraphs: Lista de parágrafos individuais (para regras sensíveis ao contexto)
    """
    issues = []
    
    # Regra 1: Maiúscula após reticências no mesmo parágrafo
    issues.extend(detect_uppercase_after_ellipsis(text))
    
    # Regra 2: Substantivos consecutivos sem conjunção
    if nlp:
        issues.extend(detect_consecutive_nouns(text))
    
    # Regra 3: Maiúsculas a meio de frase (usando contexto de parágrafos)
    if nlp:
        issues.extend(detect_midsentence_capitals(text, paragraphs))
    
    # Regra 4: "já agora" sem vírgula à frente
    issues.extend(detect_ja_agora_without_comma(text))
    
    return issues


def detect_uppercase_after_ellipsis(text):
    """Deteta maiúsculas após reticências dentro do mesmo parágrafo."""
    issues = []
    
    # Padrão: reticências (… ou ...) + espaço(s) + maiúscula
    pattern = re.compile(r'(\.{3}|…)\s+([A-ZÀÁÂÃÉÈÊÍÓÔÕÖÚÇ])')
    
    lines = text.split('\n')
    offset = 0
    
    for line_num, line in enumerate(lines, 1):
        matches = pattern.finditer(line)
        
        for match in matches:
            # Verificar se não é início de linha (após newline é ok)
            if match.start() > 0:
                issues.append({
                    'line': line_num,
                    'offset': offset + match.start(),
                    'length': len(match.group()),
                    'text': match.group(),
                    'message': 'Maiúscula após reticências no mesmo parágrafo',
                    'rule': 'MAIUSCULA_APOS_RETICENCIAS',
                    'category': 'Custom'
                })
        
        offset += len(line) + 1  # +1 para o \n
    
    return issues


def detect_consecutive_nouns(text):
    """Deteta substantivos consecutivos sem conjunção."""
    issues = []
    
    if not nlp:
        return issues
    
    doc = nlp(text)
    
    for i in range(len(doc) - 1):
        token1 = doc[i]
        token2 = doc[i + 1]
        
        # Verificar se são dois substantivos consecutivos
        if token1.pos_ == "NOUN" and token2.pos_ == "NOUN":
            # Ignorar casos com pontuação entre eles
            if i + 2 < len(doc) and doc[i + 1].is_punct:
                continue
            
            issues.append({
                'line': None,
                'offset': token1.idx,
                'length': len(token1.text) + 1 + len(token2.text),
                'text': f"{token1.text} {token2.text}",
                'message': 'Dois substantivos consecutivos - falta conjunção?',
                'rule': 'SUBSTANTIVOS_CONSECUTIVOS',
                'category': 'Custom'
            })
    
    return issues


def detect_midsentence_capitals(full_text, paragraphs):
    """Deteta maiúsculas a meio de frase que não sejam nomes próprios.
    
    Lógica simples: 
    - Início de frase → maiúscula sempre OK (qualquer palavra)
    - Meio de frase → maiúscula só OK se for nome próprio ou lista de exclusão
    """
    issues = []
    
    if not nlp:
        return issues
    
    current_offset = 0
    
    for para_text in paragraphs:
        if not para_text.strip():
            current_offset += len(para_text) + 1
            continue
        
        doc = nlp(para_text)
        
        for i, token in enumerate(doc):
            # Só processar tokens que começam com maiúscula
            if not (token.text and token.text[0].isupper()):
                continue
            
            # Ignorar pontuação
            if token.is_punct:
                continue
            
            # ===== VERIFICAR SE É INÍCIO DE FRASE =====
            
            is_sentence_start = False
            
            # Caso 1: Primeiro token do parágrafo
            if i == 0:
                is_sentence_start = True
            
            # Caso 2: Token anterior é pontuação de fim de frase
            elif i >= 1 and doc[i - 1].text in ['.', '!', '?', '…']:
                is_sentence_start = True
            
            # Caso 3: Dois tokens atrás é pontuação (cobre "texto. Palavra")
            elif i >= 2 and doc[i - 2].text in ['.', '!', '?', '…']:
                is_sentence_start = True
            
            # Se é início de frase → maiúscula sempre OK
            if is_sentence_start:
                continue
            
            # ===== AGORA ESTAMOS A MEIO DE FRASE =====
            # Maiúscula só é legítima se:
            
            # 1. É nome próprio identificado pelo spaCy
            if token.pos_ == "PROPN":
                continue
            
            # 2. É abreviatura de tratamento (Sr., Dra., etc.)
            if is_abreviatura_tratamento(token.text):
                continue
            
            # 3. Está na lista de exclusão personalizada (BA, Glass, JMP, etc.)
            if should_exclude_match(token.text):
                continue
            
            # ===== SE CHEGOU AQUI: ERRO =====
            # Maiúscula a meio de frase que não é justificada
            
            global_offset = current_offset + token.idx
            
            issues.append({
                'line': None,
                'offset': global_offset,
                'length': len(token.text),
                'text': token.text,
                'message': 'Maiúscula a meio de frase - verificar se não é erro de capitalização',
                'rule': 'MAIUSCULA_MEIO_FRASE',
                'category': 'Custom'
            })
        
        current_offset += len(para_text) + 1
    
    return issues


def detect_ja_agora_without_comma(text):
    """Deteta a expressão 'já agora' sem vírgula.
    
    Regras:
    - Meio de frase: deve ter vírgula ANTES → "disse, já agora"
    - Início de frase: deve ter vírgula DEPOIS → "Já agora, disse"
    
    Exemplos corretos:
    - "Disse, já agora, que..." → OK
    - "Já agora, disse que..." → OK
    
    Exemplos errados:
    - "Disse já agora que..." → SINALIZAR (falta vírgula antes)
    - "Já agora disse que..." → SINALIZAR (falta vírgula depois)
    """
    issues = []
    
    # Padrão: captura "já agora" com contexto antes e depois
    # Grupos: (texto_antes) (já agora) (texto_depois)
    pattern = re.compile(r'(\S+)?\s*(já agora)\s*(\S+)?', re.IGNORECASE)
    
    for match in pattern.finditer(text):
        ja_agora_text = match.group(2)
        ja_agora_start = match.start(2)
        before = match.group(1)  # Palavra/pontuação antes (se existir)
        after = match.group(3)   # Palavra/pontuação depois (se existir)
        
        # Determinar se é início de frase
        is_sentence_start = False
        
        # Verificar início do documento
        if match.start() == 0 or match.start(2) == 0:
            is_sentence_start = True
        else:
            # Verificar se há pontuação de fim de frase nos últimos 20 caracteres
            text_before = text[max(0, match.start() - 20):match.start()]
            # Procurar pela última ocorrência de pontuação de fim de frase
            last_punct_pos = max(
                text_before.rfind('.'),
                text_before.rfind('!'),
                text_before.rfind('?'),
                text_before.rfind('…')
            )
            if last_punct_pos != -1:
                # Há pontuação antes, verificar se só há whitespace entre pontuação e "já agora"
                between = text_before[last_punct_pos + 1:]
                if between.strip() == '':
                    is_sentence_start = True
        
        # CASO 1: Início de frase → deve ter vírgula DEPOIS
        if is_sentence_start:
            # Verificar se tem vírgula depois
            # Olhar para os próximos caracteres após "já agora"
            if after and after[0] not in [',', '.', '!', '?', '…']:
                issues.append({
                    'line': None,
                    'offset': ja_agora_start,
                    'length': len(ja_agora_text),
                    'text': ja_agora_text,
                    'message': 'Expressão "já agora" no início de frase deve ter vírgula depois: "Já agora, ..."',
                    'rule': 'JA_AGORA_SEM_VIRGULA_DEPOIS',
                    'category': 'Custom'
                })
        
        # CASO 2: Meio de frase → deve ter vírgula ANTES
        else:
            # Verificar se tem vírgula antes
            if before and before[-1] not in [',']:
                issues.append({
                    'line': None,
                    'offset': ja_agora_start,
                    'length': len(ja_agora_text),
                    'text': ja_agora_text,
                    'message': 'Expressão "já agora" a meio de frase deve ter vírgula antes: "..., já agora"',
                    'rule': 'JA_AGORA_SEM_VIRGULA_ANTES',
                    'category': 'Custom'
                })
    
    return issues


def extract_text_from_docx(filepath):
    """Extrai texto de um ficheiro DOCX, apenas de Body Text, removendo timestamps e excluindo Heading 3.
    Retorna: (texto_completo, lista_de_paragrafos)
    """
    try:
        doc = Document(filepath)
        paragraphs = []
        
        # Padrão para timestamps: HH:MM:SS seguido de tab
        timestamp_pattern = re.compile(r'^\d{1,2}:\d{2}:\d{2}\t')
        
        for para in doc.paragraphs:
            # Verificar o estilo do parágrafo
            style_name = para.style.name if para.style else ""
            
            # Apenas processar Body Text (excluir Heading 3 e outros estilos)
            if "Body Text" in style_name or style_name == "Normal":
                text = para.text
                if text.strip():
                    # Remover timestamp do início da linha
                    text = timestamp_pattern.sub('', text)
                    if text.strip():  # Só adicionar se ainda houver texto
                        paragraphs.append(text)
        
        # Retornar AMBOS: texto completo (para LT) e lista de parágrafos (para análise custom)
        return "\n".join(paragraphs), paragraphs
    except Exception as e:
        print(f"Erro ao ler ficheiro DOCX: {e}")
        return None, None


def main():
    # ALTERAR AQUI O NOME DO FICHEIRO
    filepath = "exemplo.docx"
    
    # Se quiser usar argumento da linha de comandos, descomente:
    # if len(sys.argv) >= 2:
    #     filepath = sys.argv[1]
    
    # Extrair texto do DOCX
    print(f"A ler ficheiro: {filepath}")
    text, paragraphs = extract_text_from_docx(filepath)
    
    if not text or not text.strip():
        print("Ficheiro vazio ou sem texto extraível.")
        return 1
    
    print(f"Texto extraído: {len(text)} caracteres")
    print("A enviar para LanguageTool...\n")
    
    # Enviar para LanguageTool
    data = urllib.parse.urlencode({
        "text": text,
        "language": LANG,
        "disabledRules": ",".join(DISABLED_RULES),
    }).encode("utf-8")
    
    try:
        req = urllib.request.Request(LT_URL, data=data, method="POST")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = resp.read().decode("utf-8")
    except Exception as e:
        print(f"Erro ao contactar LanguageTool em {LT_URL}: {e}")
        print("\nVerifica se o servidor está a correr!")
        print("Execute: java -jar languagetool-server.jar --port 8010")
        return 2
    
    obj = json.loads(payload)
    lt_matches = obj.get("matches", [])
    
    # Filtrar matches do LT que contenham palavras excluídas
    filtered_lt_matches = []
    excluded_count = 0
    for m in lt_matches:
        off = m.get("offset", 0)
        length = m.get("length", 0)
        frag = text[off: off + length]
        
        if not should_exclude_match(frag):
            filtered_lt_matches.append(m)
        else:
            excluded_count += 1
    
    # Adicionar deteções customizadas
    print("A executar deteções customizadas...")
    custom_issues = detect_custom_patterns(text, paragraphs)
    
    # Converter issues customizadas para formato similar ao LT
    for issue in custom_issues:
        filtered_lt_matches.append({
            'offset': issue['offset'],
            'length': issue['length'],
            'message': issue['message'],
            'rule': {'id': issue['rule'], 'category': {'name': issue['category']}},
            'replacements': []
        })
    
    matches = filtered_lt_matches
    
    if excluded_count > 0:
        print(f"ℹ️  {excluded_count} sugestões excluídas (palavras na lista de exclusão)\n")
    
    if not matches:
        print("✓ Sem sugestões. Texto parece correto!")
        return 0
    
    # Mapear offset -> (linha, coluna)
    line_starts = [0]
    for i, ch in enumerate(text):
        if ch == "\n":
            line_starts.append(i + 1)
    
    def offset_to_line_col(off):
        lo, hi = 0, len(line_starts) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            if line_starts[mid] <= off:
                lo = mid + 1
            else:
                hi = mid - 1
        line = hi
        col = off - line_starts[line]
        return line + 1, col + 1
    
    print(f"┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓")
    lt_count = len(filtered_lt_matches) - len(custom_issues)
    custom_count = len(custom_issues)
    print(f"   ENCONTRADAS {len(matches)} SUGESTÕES")
    print(f"   LanguageTool: {lt_count} | Custom: {custom_count}")
    print(f"┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛\n")
    
    for idx, m in enumerate(matches, 1):
        off = m.get("offset", 0)
        length = m.get("length", 0)
        message = m.get("message", "").strip()
        rule = (m.get("rule") or {}).get("id", "")
        category = (m.get("rule") or {}).get("category", {}).get("name", "")
        replacements = [r.get("value", "") for r in m.get("replacements", [])][:3]
        
        frag = text[off: off + length]
        line, col = offset_to_line_col(off)
        
        # Indicar se é deteção LT ou Custom
        source = "🔧 Custom" if category == "Custom" else "📝 LT"
        
        print(f"[{idx}] {source} | Linha {line}, coluna {col}")
        print(f"    Trecho: «{frag}»")
        if message:
            print(f"    Problema: {message}")
        if category and category != "Custom":
            print(f"    Categoria: {category}")
        if replacements:
            print(f"    Sugestões: {', '.join(repr(r) for r in replacements)}")
        print(f"    Regra: {rule}")
        print("-" * 70)
    
    print(f"\n✓ Análise completa. Total: {len(matches)} sugestões.")
    return 0

if __name__ == "__main__":
    sys.exit(main())