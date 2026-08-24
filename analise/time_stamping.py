import re
from datetime import datetime
from docx import Document
document = Document("exemplo.docx")
text = '\n'.join([paragraph.text for paragraph in document.paragraphs])
time_stamps = re.findall(r'\d\d:\d\d:\d\d', text)
pairs = [(time_stamps[i], time_stamps[i+1]) for i in
range(len(time_stamps)-1)]
equal_time_stamps = [t1 for t1, t2 in pairs if t1 == t2]
for time_stamp in equal_time_stamps:
    print(time_stamp)

for t1, t2 in pairs:
    dt1 = datetime.strptime(t1, '%H:%M:%S')
    dt2 = datetime.strptime(t2, '%H:%M:%S')
    if dt1 > dt2:
        print(t1)
        