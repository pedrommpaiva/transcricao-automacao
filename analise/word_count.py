import docx
from collections import Counter
import pandas as pd
import re

# Abrir o documento e extrair o texto
document = docx.Document("exemplo.docx")
text = ' '.join([paragraph.text for paragraph in document.paragraphs])

# Converter para minúsculas e remover pontuação
text = text.lower()
text = re.sub(r'[^\w\s]', '', text)  # Remove todos os caracteres que não são letras, números ou espaços

# Dividir o texto em palavras
words = text.split()

# Contar a frequência das palavras
word_counts = Counter(words)

# Converter para um DataFrame do pandas
df = pd.DataFrame(word_counts.items(), columns=['Word', 'Frequency'])

# Ordenar pela frequência, em ordem decrescente
df = df.sort_values(by='Frequency', ascending=False)

# Guardar no Excel
df.to_excel("word_frequencies.xlsx", index=False)
