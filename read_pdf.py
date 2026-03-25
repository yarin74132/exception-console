import pypdf
import sys

pdf_path = r"c:\Users\yarin.izhak\OneDrive - Matrix IT Ltd\Desktop\app for automation\sentrigo-XMLAPIversion4.6.3-150617-1440-204.pdf"
reader = pypdf.PdfReader(pdf_path)

output = ""
for i, page in enumerate(reader.pages):
    text = page.extract_text()
    if 'service=sensor' in text or 'service=database' in text or 'request=SENSORS' in text or 'request=DBMS' in text or 'List Sensors' in text or 'List Databases' in text or 'Get Sensors' in text or 'SENSORS' in text:
        output += f"\n--- Page {i+1} ---\n{text}\n"

with open("pdf_excerpt.txt", "w", encoding="utf-8") as f:
    f.write(output[:50000])

print(f"Extracted {len(output)} chars from PDF matches.")
