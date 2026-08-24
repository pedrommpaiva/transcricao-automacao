from docx import Document

# Função para verificar concordância artigo-substantivo
def verificar_concordancia_artigo_substantivo(palavras):
    discordancias = []
    # Dicionário de substantivos com género e número
    substantivos = {
        "javali": {"singular": "masculino", "plural": "masculino"},
        "gazela": {"singular": "feminino", "plural": "feminino"},
        # Adicionar mais substantivos conforme necessário
    }

    for i, palavra in enumerate(palavras):
        if palavra in ["o", "a", "os", "as", "do", "da", "dos", "das"]:
            if i + 1 < len(palavras):
                substantivo = palavras[i + 1]
                if substantivo in substantivos:
                    genero_artigo = "masculino" if palavra in ["o", "os", "do", "dos"] else "feminino"
                    numero_artigo = "singular" if palavra in ["o", "a", "do", "da"] else "plural"
                    if (substantivos[substantivo]["singular"] != genero_artigo or
                        substantivos[substantivo]["plural"] != numero_artigo):
                        discordancias.append(f"Discordância: {palavra} {substantivo}")
    return discordancias

# Função para verificar concordância substantivo-adjetivo
def verificar_concordancia_substantivo_adjetivo(palavras):
    discordancias = []
    # Exemplo simples: adicionar regras mais complexas conforme necessário
    concordancia = {
        "bonito": {"masculino": "singular", "feminino": None},
        "bonita": {"feminino": "singular", "masculino": None},
        # Expandir conforme necessário
    }
    
    for i, palavra in enumerate(palavras):
        if palavra in concordancia:
            # Verificar se há um substantivo antes que não concorda
            if i > 0 and palavras[i - 1] in concordancia:
                discordancias.append(f"Discordância: {palavras[i - 1]} {palavra}")
    return discordancias

# Função para verificar concordância sujeito-verbo
def verificar_concordancia_sujeito_verbo(palavras):
    discordancias = []
    # Exemplo simplificado: sujeito e verbo devem concordar em número
    sujeitos = ["menino", "meninos", "flor", "flores"]  # Adicionar conforme necessário
    verbos = {"corre": "singular", "correm": "plural"}  # Exemplo básico

    for i, palavra in enumerate(palavras):
        if palavra in verbos:
            sujeito = palavras[i - 1] if i > 0 else None
            if sujeito and sujeito in sujeitos:
                if verbos[palavra] != ("plural" if sujeito.endswith("s") else "singular"):
                    discordancias.append(f"Discordância: {sujeito} {palavra}")
    return discordancias

# Função principal para análise do documento
def analisar_documento(caminho):
    doc = Document(caminho)
    discordancias_total = []
    for paragrafo in doc.paragraphs:
        palavras = paragrafo.text.split()
        discordancias_total.extend(verificar_concordancia_artigo_substantivo(palavras))
        discordancias_total.extend(verificar_concordancia_substantivo_adjetivo(palavras))
        discordancias_total.extend(verificar_concordancia_sujeito_verbo(palavras))
    return discordancias_total

# Exemplo de uso
caminho_documento = "teu_documento.docx"
discordancias = analisar_documento(caminho_documento)
if discordancias:
    print("Discordâncias encontradas:")
    for d in discordancias:
        print(d)
else:
    print("Nenhuma discordância encontrada.")
