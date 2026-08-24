from docx import Document
from collections import Counter
import re

# List of small words to ignore (in Portuguese)
ignore_words = ['a', 'o', 'as', 'os', 'da', 'do', 'de', 'e']

# Initialize Counter for word frequency and sequences
word_freq = Counter()
sequences_freq = {2: Counter(), 3: Counter(), 4: Counter(), 5: Counter()}

# Load the Word document
doc = Document("exemplo.docx")

# Loop through paragraphs
for para in doc.paragraphs:
    if para.style.name == 'Body Text':  # Only consider 'Body Text' styled paragraphs
        # Tokenize text into words
        words = re.findall(r'\b\w+\b', para.text.lower())  # Assuming case-insensitive
        words = [word for word in words if not word.isnumeric()]  # Exclude numbers
        words = [word for word in words if word not in ignore_words]  # Exclude small words

        # Update word frequency
        word_freq.update(words)

        # Update sequences
        for n in [2, 3, 4, 5]:
            for i in range(len(words) - n + 1):
                sequence = ' '.join(words[i:i+n])
                sequences_freq[n][sequence] += 1

# Display or store the results
print("Single Word Frequencies:")
print(word_freq)

print("Sequence Frequencies:")
for n, freq in sequences_freq.items():
    print(f"{n}-word sequences:")
    print(freq)
