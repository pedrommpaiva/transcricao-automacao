import docx
import spacy

def find_sentences(file_name):
    nlp = spacy.load("pt_core_news_sm")
    doc = docx.Document(file_name)
    fullText = []
    for para in doc.paragraphs:
        fullText.append(para.text)
    fullText = ' '.join(fullText)
    doc_nlp = nlp(fullText)
    sentences = [sent.text for sent in doc_nlp.sents]
    for sentence in sentences:
        if "quest" in sentence and sentence.strip().endswith("?") and ":" not in sentence:
            print(sentence)

find_sentences("exemplo.docx")
