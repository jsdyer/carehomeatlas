"""Factual directory fields only. Preserve scope, missing values and source links."""
import html
import io
import re


def clean(value):
    return ' '.join(html.unescape(value).replace('’',"'").split())


def saskatchewan(source, data, base, key):
    text = data.decode('utf-8')
    count = re.search(r'out of </span>([\d,]+) results', text)
    listing = text.split('<div class="map-result">',1)[1].split('</ul>',1)[0]
    rows = []
    # A handful of source addresses omit the comma before the community.
    towns = ['Lanigan','Rockglen','Wadena','Lampman','Lucky Lake','Cabri']
    for item in re.findall(r'<li>(.*?)</li>', listing, re.S):
        match = re.search(r'<strong>(.*?)</strong><br />\s*(.*?)<br', item, re.S)
        if not match:
            raise ValueError('Unrecognized Saskatchewan listing')
        name, raw = map(clean, match.groups())
        address = re.fullmatch(r'(.+), SK,?(?: (S\d[A-Z] \d[A-Z]\d))?',raw)
        if not address:
            raise ValueError('Unrecognized Saskatchewan address '+raw)
        line, postal = address.groups()
        street, _, town = line.rpartition(',')
        if not street:
            for suffix in towns:
                if line.endswith(' '+suffix):
                    street, town = line[:-len(suffix)].strip(), suffix
                    break
            if not street and any(c.isdigit() for c in town):
                raise ValueError('Review community in '+line)
        town = town.strip()
        reports = re.findall(r'href="(https://publications\.saskatchewan\.ca(?::443)?/(?:admin/)?api/v1/products/\d+/formats/\d+/download)"',item)
        if 'Download Report' in item and not reports:
            raise ValueError('Review Saskatchewan report link')
        details={'Provincial report link':'Listed in the provincial index. Check there for availability.' if reports else 'Check the provincial index for updates'}
        rows.append(base(source,key(name,town),name,'SK',town,'Special care home',
                         street,postal,url=source['page'],details=details))
    if not count or len(rows)!=int(count[1].replace(',','')):
        raise ValueError('Incomplete Saskatchewan inspection index')
    return rows


def newfoundland(source, data, base, key):
    from pypdf import PdfReader
    lines = [clean(line) for page in PdfReader(io.BytesIO(data)).pages for line in page.extract_text().splitlines()]
    editions = {line for line in lines if line.startswith('Updated ')}
    if len(editions)!=1:
        raise ValueError('Missing or ambiguous NL directory edition')
    edition = editions.pop()
    zone, block, rows = '', [], []
    def finish():
        if not block:
            return
        numbers = [x[6:].strip() for x in block if x.startswith('Phone:')]
        if not numbers or not zone:
            raise ValueError('Incomplete NL directory entry')
        fields = block[:block.index(next(x for x in block if x.startswith('Phone:')))]
        if fields[-2].endswith(', NL.'):
            fields[-2:]=[fields[-2][:-1]+' '+fields[-1]]
        location = re.fullmatch(r'(.+), NL (A\d[A-Z] \d[A-Z]\d)',fields[-1])
        if not location:
            raise ValueError('Review NL address '+fields[-1])
        town, postal = location.groups()
        name=fields[0]
        primary = re.match(r'\(709\)\s*(\d{3})-\s*(\d{4})',numbers[0])
        phone = '(709) '+primary[1]+'-'+primary[2] if primary else ''
        rows.append(base(source,key(name,town),name,'NL',town,'Long-term care listing',
                         ', '.join(fields[1:-1]),postal,phone=phone,url=source['url'],
                         details={'Zone':zone,'Directory edition':edition,'Published phone details':' / '.join(numbers)}))
        block.clear()
    for line in lines:
        if not line or line==edition:
            continue
        if line.endswith(' ZONE'):
            finish()
            zone=line.title()
        else:
            if block and block[-1].startswith('Phone:') and not line.startswith('Phone:'):
                finish()
            block.append(line)
    finish()
    return rows


def alberta_request():
    # Same public directory query as the provincial map, covering the province.
    # Only request factual fields needed by this index. Omit photos and vacancy data.
    return dict(operationName='GetFacilitiesByBoundingBox', variables={
        'coordinateA':{'latitude':60,'longitude':-110},
        'coordinateB':{'latitude':49,'longitude':-120}, 'radiusKm':1000},
        query='''query GetFacilitiesByBoundingBox($coordinateA: CoordinateDto!, $coordinateB: CoordinateDto!, $radiusKm: Int) {
          facilitiesByBoundingBox(coordinateA: $coordinateA, coordinateB: $coordinateB, radiusKm: $radiusKm) {
            id name city province addressLine1 addressLine2 postalCode phoneNumber latitude longitude
            typeAFundedBedCount typeBFundedBedCount typeBSecureFundedBedCount typeCFundedBedCount seniorLodgeBedCount
          }
        }''')


def alberta(source, data, base):
    import json
    payload=json.loads(data)
    if payload.get('errors'):
        raise ValueError('Alberta directory returned errors')
    counts={'typeAFundedBedCount':'Type A','typeBFundedBedCount':'Type B',
            'typeBSecureFundedBedCount':'Type B secure','typeCFundedBedCount':'Type C',
            'seniorLodgeBedCount':'Seniors lodge'}
    rows=[]
    for item in payload['data']['facilitiesByBoundingBox']:
        if item['province']!='AB':
            continue
        offered={label:item[k] for k,label in counts.items() if item[k] and item[k]>0}
        if not offered:
            continue
        types=[label for label in offered if label.startswith('Type ')]
        kind='Continuing care home' if types else 'Seniors lodge'
        address=' '.join(v for v in [item['addressLine1'],item['addressLine2']] if v).replace('\u200b','')
        details={'Listed categories':', '.join(offered),
                 **{k+' beds in directory':v for k,v in offered.items()},
                 'How to verify':'Search the provincial navigator by name or community. Counts describe capacity. Categories may overlap.'}
        rows.append(base(source,item['id'],item['name'],'AB',item['city'],kind,address,item['postalCode'],
                         phone=item['phoneNumber'],url=source['page'],programs=list(offered),details=details,
                         lat=item['latitude'],lon=item['longitude']))
    return sorted(rows,key=lambda r:r['id'])
