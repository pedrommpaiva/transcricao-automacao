import docx
from datetime import datetime

# Open the Word document
document = docx.Document("exemplo.docx")

# Initialize a variable to store the previous heading
prev_heading = None

# Initialize a variable to store the index of the previous heading
prev_heading_index = None

# Iterate through the paragraphs in the document
for i in range(len(document.paragraphs)):
    paragraph = document.paragraphs[i]
    # Check if the paragraph is a Heading 3
    if paragraph.style.name == 'Heading 3':
        # Compare the current heading to the previous heading
        if prev_heading == paragraph.text:
            # If they are equal, print a message
            print("Two consecutive Heading 3 are equal:", prev_heading)
            # Iterate through the lines after the previous heading
            for j in range(prev_heading_index+1, i):
                try:
                    # Get the timestamp from the next line
                    timestamp = document.paragraphs[j].runs[0].text
                    #Converting the timestamp to datetime
                    timestamp = datetime.strptime(timestamp, '%H:%M:%S')
                    #Printing the time in format HH:MM:SS
                    print("Timestamp: ", timestamp.strftime('%H:%M:%S'))
                except ValueError:
                    # If the line is not a timestamp, continue to the next line
                    continue
                except IndexError:
                    print("No next line found for this paragraph")
        # Update the previous heading variable and index
        prev_heading = paragraph.text
        prev_heading_index = i