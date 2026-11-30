"""Match provincial inspection indexes to the published care directory."""
import json
import os
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import date, datetime, timezone
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

from refresh import ROOT, fetch

NS_INDEX = 'https://novascotia.ca/dhw/ccs/ltc-inspection-reports/'
NS_FEED = 'https://notices.novascotia.ca/feeds/care-facility-reports.atom'
ON_PORTAL = 'https://publicreports.mltc.gov.on.ca/'
NS_ATOM = '{http://www.w3.org/2005/Atom}'


def norm(value):
    ascii_value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().casefold()
    return ''.join(re.findall('[a-z0-9]+', ascii_value))


def matches_address(text, row):
    lines = {norm(line) for line in text.splitlines() if line.strip()}
    postals = {norm(code) for code in re.findall(r'\b[A-Z]\d[A-Z]\s?\d[A-Z]\d\b', text, re.I)}
    return norm(row['name']) in lines and norm(row['address']) in lines and norm(row['postal']) in postals


def identity(row):
    return {key:row[key] for key in ('name', 'address', 'community', 'postal')}


def nova_scotia(rows, raw):
    feed = ET.fromstring(raw)
    lookup = defaultdict(list)
    for row in rows:
        if row['province'] == 'NS':
            lookup[(norm(row['name']), norm(row['community']))].append(row)
    homes = {}
    entries = feed.findall(NS_ATOM+'entry')
    if not entries:
        raise ValueError('No entries in the Nova Scotia report feed')
    for entry in entries:
        labels = {e.get('class'):e.text or '' for e in entry.iter() if e.get('class')}
        key = (norm(labels.get('name','')), norm(labels.get('city','')))
        candidates = lookup.get(key, [])
        if len(candidates) != 1:
            continue
        row = candidates[0]
        # Require a matching civic number as well as the exact normalized name and town.
        street_number = lambda value: re.match(r'\s*(\d+[a-z]?)\b', value, re.I)
        left, right = street_number(labels.get('st','')), street_number(row['address'])
        if not left or not right or left[1].casefold() != right[1].casefold():
            continue
        link = entry.find(NS_ATOM+"link[@rel='alternate']")
        if link is None or link.get('type') != 'application/pdf':
            raise ValueError('Unexpected Nova Scotia report format')
        url = link.attrib['href']
        target = urlsplit(url)
        if target.scheme != 'https' or target.netloc != 'notices.novascotia.ca' or not target.path.endswith('.pdf'):
            raise ValueError('Unexpected Nova Scotia report link')
        month = link.attrib['title'].split()[0]
        datetime.strptime(month, '%Y-%m')
        published = datetime.fromisoformat(entry.findtext(NS_ATOM+'published')).date().isoformat()
        item = dict(label='Licensing and inspection report', period=month, published=published, url=url)
        record = homes.setdefault(row['id'], dict(identity=identity(row), source=NS_INDEX, reports=[]))
        if not any(x['url']==url for x in record['reports']):
            record['reports'].append(item)
    for home in homes.values():
        home['reports'].sort(key=lambda r:(r['period'], r['published'], r['url']), reverse=True)
    return homes, feed.findtext(NS_ATOM+'updated')


def ontario(page, row, home_code):
    source = ON_PORTAL + 'reports?' + urlencode({'home':home_code,'guestUserLang':'en-CA'})
    page.goto(source, wait_until='domcontentloaded', timeout=60000)
    links = page.locator('a[data-url^="/reportDetails?detailId="]')
    links.first.wait_for(timeout=60000)
    body = page.locator('body').inner_text()
    if not matches_address(body, row):
        raise ValueError('Ontario identity changed: '+row['name'])
    reports = []
    for link in links.all():
        target = urljoin(ON_PORTAL, link.get_attribute('data-url'))
        parsed = urlsplit(target)
        if (parsed.scheme != 'https' or parsed.netloc != 'publicreports.mltc.gov.on.ca' or
            parsed.path.casefold() != '/reportdetails' or parse_qs(parsed.query).get('homeId') != [home_code]):
            raise ValueError('Unexpected public report link')
        label = ' '.join(link.inner_text().split())
        match = re.fullmatch(r'(.+?) ([A-Z][a-z]+ \d{1,2}, \d{4})',label)
        if not match:
            raise ValueError('Ontario report date label changed: '+label)
        reports.append(dict(label=match[1], period=datetime.strptime(match[2],'%B %d, %Y').date().isoformat(),url=target+'&guestUserLang=en-CA'))
    reports.sort(key=lambda r:(r['period'],r['url']),reverse=True)
    # Read the first document's own labelled fields. Report dates and onsite visits are distinct.
    latest = reports[0]
    page.goto(latest['url'],wait_until='domcontentloaded',timeout=60000)
    page.wait_for_function("document.body.innerText.length > 500 && /Report Issue Date|Inspection Number|Director.s Order|Public Report|Notice of/i.test(document.body.innerText)",timeout=35000)
    detail = ' '.join(page.locator('body').inner_text().split())
    if match := re.search(r'Report Issue Date:\s*([A-Z][a-z]+ \d{1,2}, \d{4})', detail):
        latest['issued'] = datetime.strptime(match[1],'%B %d, %Y').date().isoformat()
    if match := re.search(r'Inspection Number:\s*([\d-]{6,30})\b', detail):
        latest['number'] = match[1]
    if match := re.search(r'inspection occurred onsite on the following date\(s\):\s*([a-zA-Z\d, &–-]{4,150})\.', detail, re.I):
        latest['onsite'] = match[1].strip()
    # A type explicitly designated as follow-up is useful; never infer resolution from issue dates.
    if re.search(r'Inspection Type:\s*Follow[ -]?up\b',detail,re.I):
        latest['followup_type'] = True
    return dict(identity=identity(row), source=source, reports=reports)


def refresh():
    from playwright.sync_api import sync_playwright, Error
    records = json.loads((ROOT/'web/data/latest.json').read_text())['records']
    directory = {r['id']:r for r in records}
    targets = json.loads((ROOT/'config.json').read_text())['ontario_report_homes']
    homes, ns_updated = nova_scotia(records, fetch(NS_FEED)[0])
    options = dict(args=['--no-sandbox'])
    if binary := os.getenv('CAREHOME_CHROMIUM'):
        options['executable_path'] = binary
    if proxy := os.getenv('CAREHOME_PROXY'):
        options['proxy'] = {'server':proxy}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**options)
        page = browser.new_page()
        for directory_id, code in targets.items():
            row = directory[directory_id]
            if row['province'] != 'ON' or row['kind'] != 'Long-Term Care Home':
                raise ValueError('Ontario inspection mapping requires a long-term care home')
            for attempt in range(2):
                try:
                    homes[directory_id] = ontario(page, row, code)
                    break
                except Error:
                    if attempt:
                        raise
            print(directory_id, len(homes[directory_id]['reports']), flush=True)
        browser.close()
    if not any(key.startswith('ns-') for key in homes):
        raise ValueError('No Nova Scotia facility matches')
    path = ROOT/'web/data/inspections.json'
    if path.exists() and len(homes) < len(json.loads(path.read_text())['homes']) * .85:
        raise ValueError('Unexpected fall in matched facilities; retaining previous capture')
    data = dict(checked_at=datetime.now(timezone.utc).isoformat(timespec='seconds'), ns_feed_updated=ns_updated,
                matched_homes=len(homes), homes=homes)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=1)+'\n')
    temp.replace(path)


if __name__ == '__main__':
    refresh()
