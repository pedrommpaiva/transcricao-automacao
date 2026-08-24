from collections import Counter
from docx import Document
import pandas as pd
import re

# Função para ler o conteúdo do ficheiro Word
def read_word_file(file_path):
    doc = Document(file_path)
    text = " ".join(paragraph.text for paragraph in doc.paragraphs)
    return text

# Função para extrair sequências de palavras e contar frequências
def count_word_sequences(text, sequence_length):
    # Limpar o texto, removendo pontuação e colocando tudo em minúsculas
    cleaned_text = re.sub(r'[^\w\s]', '', text.lower())
    words = cleaned_text.split()

    # Criar uma lista de sequências de palavras de tamanho sequence_length
    sequences = [" ".join(words[i:i + sequence_length]) for i in range(len(words) - sequence_length + 1)]
    
    # Contar as frequências de cada sequência
    sequence_counts = Counter(sequences)
    return sequence_counts.most_common(1000)

# Função principal para gerar o Excel com sequências de 2 a 5 palavras
def generate_word_sequences_excel(file_path, output_path):
    # Ler o conteúdo do arquivo Word
    text = read_word_file(file_path)
    
    # Contar sequências de palavras de diferentes comprimentos
    sequences_data = {
        '2-word': count_word_sequences(text, 2),
        '3-word': count_word_sequences(text, 3),
        '4-word': count_word_sequences(text, 4),
        '5-word': count_word_sequences(text, 5)
    }
    
    # Criar um DataFrame para cada tipo de sequência e adicionar ao Excel
    with pd.ExcelWriter(output_path) as writer:
        for name, sequences in sequences_data.items():
            # Criar DataFrame com as sequências e suas frequências
            df = pd.DataFrame(sequences, columns=[f'{name} Sequence', 'Frequency'])
            df.to_excel(writer, sheet_name=name, index=False)

# Definir os caminhos para o ficheiro Word de entrada e o Excel de saída
file_path = 'exemplo.docx'  # Substitua pelo nome do arquivo Word
output_path = 'sequencias_mais_frequentes.xlsx'  # Nome do arquivo Excel de saída

# Gerar o arquivo Excel com as sequências
generate_word_sequences_excel(file_path, output_path)

print(f"Arquivo Excel '{output_path}' criado com sucesso!")
