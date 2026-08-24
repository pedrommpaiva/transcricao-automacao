import docx
import nltk

nltk.download('punkt')

def find_sentences(file_name):
    doc = docx.Document(file_name)
    fullText = []
    for para in doc.paragraphs:
        fullText.append(para.text)
    fullText = ' '.join(fullText)
    sentences = nltk.sent_tokenize(fullText)
    for sentence in sentences:
        if "pergunt" in sentence and sentence[-1] == "?" and ":" not in sentence:
            print(sentence)

find_sentences("exemplo.docx")
