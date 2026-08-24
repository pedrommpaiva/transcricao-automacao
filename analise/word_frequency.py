import docx
from collections import Counter
document =  docx.Document("exemplo.docx")
text = ' '.join([paragraph.text for paragraph in document.paragraphs])
text = text.lower()
words = text.split()
word_counts = Counter(words)
for word, count in word_counts.most_common():
	print(f"{word}: {count}")