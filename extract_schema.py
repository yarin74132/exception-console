import xml.etree.ElementTree as ET

xml_file = r"c:\Users\yarin.izhak\OneDrive - Matrix IT Ltd\Desktop\app for automation\xmlapi_mc.xsd.xml"
with open(xml_file, 'r', encoding='utf-8') as f:
    content = f.read()

# Try to parse
try:
    # remove namespaces for easy reading
    import re
    content = re.sub(r'\sxmlns="[^"]+"', '', content, count=1)
    root = ET.fromstring(content)
    
    print("--- SENSOR IMPL ---")
    for ct in root.findall(".//{http://www.w3.org/2001/XMLSchema}complexType[@name='sensorImpl']"):
        for elem in ct.findall(".//{http://www.w3.org/2001/XMLSchema}element"):
            print(f"Element: {elem.get('name')} type={elem.get('type')}")
        for attr in ct.findall(".//{http://www.w3.org/2001/XMLSchema}attribute"):
            print(f"Attr: {attr.get('name')} type={attr.get('type')}")

    print("\n--- DATABASE IMPL/ELEMENT ---")
    for ct in root.findall(".//{http://www.w3.org/2001/XMLSchema}element[@name='database']"):
        print(f"Element DATABASE defined as type {ct.get('type')}")
        
    for ct in root.findall(".//{http://www.w3.org/2001/XMLSchema}complexType[@name='database']"):
        for elem in ct.findall(".//{http://www.w3.org/2001/XMLSchema}element"):
            print(f"Element: {elem.get('name')} type={elem.get('type')}")
        for attr in ct.findall(".//{http://www.w3.org/2001/XMLSchema}attribute"):
             print(f"Attr: {attr.get('name')} type={attr.get('type')}")

except Exception as e:
    print(e)
