"""Recheck a rotating batch of public ministry report lists against the current directory."""
import argparse
import asyncio
import csv
import io
import json
import os
import re
from datetime import date, datetime, timezone
from urllib.parse import urlencode

from inspections import ON_PORTAL, identity, matches_address, norm
from refresh import ROOT, fetch

CANDIDATES = ('https://data.ontario.ca/dataset/42df36df-04a0-43a9-8ad4-fac5e0e22244/'
              'resource/f8c54e4a-62b6-4efa-9ce6-a0de42a3867b/download/ltc_immunization_data.csv')
POSTAL = re.compile(r'\b[A-Z]\d[A-Z]\s?\d[A-Z]\d\b', re.I)
MAX_AGE = 90


def collect_codes(raw):
    codes = set()
    for record in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
        code = record['LTC_Home_Number'].strip().upper()
        if re.fullmatch('[0-9]{1,4}',code):
            code = code.zfill(4)
        if not re.fullmatch('[A-Z0-9]{4}',code):
            raise ValueError('Unexpected ministry home code')
        codes.add(code)
    if not codes:
        raise ValueError('No official home codes')
    return codes


def match(text, by_postal):
    candidates = {r['id']:r for p in POSTAL.findall(text) for r in by_postal.get(norm(p), [])
                  if matches_address(text, r)}
    return next(iter(candidates.values())) if len(candidates)==1 else None


def valid_matches(snapshot, records, today=None):
    today = today or date.today()
    homes = {}
    for code, entry in snapshot.get('checks',{}).items():
        row = records.get(entry.get('id'))
        if (row and row['kind']=='Long-Term Care Home' and row['province']=='ON' and
                identity(row)==entry['identity'] and 0 <= (today-date.fromisoformat(entry['checked'])).days <= MAX_AGE):
            homes.setdefault(row['id'],[]).append(dict(code=code, date=entry['checked'], url=portal(code)))
    return {k:v[0] for k,v in homes.items() if len(v)==1}


def portal(code):
    return ON_PORTAL+'reports?'+urlencode({'home':code,'guestUserLang':'en-CA'})


async def refresh(limit):
    from playwright.async_api import async_playwright, Error
    cfg = json.loads((ROOT/'config.json').read_text())
    datestr = datetime.now(timezone.utc).date().isoformat()
    codes = collect_codes(fetch(CANDIDATES)[0]) | set(cfg['ontario_report_homes'].values())
    records = json.loads((ROOT/'web/data/latest.json').read_text())['records']
    by_postal = {}
    for row in records:
        if row['province']=='ON' and row['kind']=='Long-Term Care Home' and row['postal'] and row['address']:
            by_postal.setdefault(norm(row['postal']),[]).append(row)
    parent = ROOT/'web/data'
    path = parent/'ontario-report-directories.json'
    previous = json.loads(path.read_text()) if path.exists() else {'checks':{}}
    checks = previous['checks']
    # New candidates then least-recently reviewed. Two pages at a time; no document downloads.
    ordered = sorted(codes,key=lambda code:(previous.get('attempted',{}).get(code,''),code))[:limit]
    pending = iter(ordered)
    errors = []
    attempted = dict(previous.get('attempted',{}))
    stop = asyncio.Event()
    consecutive_errors = 0
    count = 0
    options = {'args':['--no-sandbox']}
    if binary := os.getenv('CAREHOME_CHROMIUM'):
        options['executable_path']=binary
    if proxy := os.getenv('CAREHOME_PROXY'):
        options['proxy']={'server':proxy}
    async with async_playwright() as p:
        browser = await p.chromium.launch(**options)
        async def worker():
            nonlocal count, consecutive_errors
            page = await browser.new_page()
            for code in pending:
                if stop.is_set():
                    break
                attempted[code] = datestr
                try:
                    response = await page.goto(portal(code),wait_until='domcontentloaded',timeout=35000)
                    if not response or response.status != 200:
                        status = response.status if response else 'no response'
                        if status in (403, 429, 503):
                            stop.set()
                        raise ValueError(f'HTTP {status}')
                    await page.wait_for_function(
                        r"document.body.innerText.includes('To request historical reports') || /This page does not exist|No home found|no records found|home not found/i.test(document.body.innerText)",
                        timeout=12000)
                    body = await page.locator('body').inner_text()
                    row = match(body,by_postal)
                    checks[code] = dict(checked=datestr, **({'id':row['id'],'identity':identity(row)} if row else {}))
                    consecutive_errors = 0
                    count += 1
                    if count % 20 == 0:
                        print('Checked',count,'of',len(ordered),flush=True)
                except (Error,ValueError) as exc:
                    errors.append(code)
                    consecutive_errors += 1
                    if consecutive_errors >= 3:
                        stop.set()
                    print('Unable to confirm public page for',code,str(exc).splitlines()[0][:140],flush=True)
                await asyncio.sleep(0.4)
            await page.close()
        await asyncio.gather(worker(),worker())
        await browser.close()
    # Keep formerly verified rows on transient errors, but they expire at build time.
    if not count:
        raise ValueError('Unexpected number of unavailable public facility pages; retaining previous capture')
    # Avoid repeatedly preferring removed or unavailable codes. Preserve the original verification date.
    data = dict(checked_at=datetime.now(timezone.utc).isoformat(timespec='seconds'), source=CANDIDATES,
                candidate_codes=len(codes), checks=checks, attempted=attempted,
                batch_checked=count, batch_unavailable=len(errors), batch_stopped=stop.is_set())
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
    tmp.replace(path)
    print('Verified Ontario directory links:',len(valid_matches(data,{r['id']:r for r in records})),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit',type=int,default=30,help='Number of candidate public home pages to check')
    args = parser.parse_args()
    if args.limit < 1:
        parser.error('Use a positive batch size')
    asyncio.run(refresh(args.limit))
