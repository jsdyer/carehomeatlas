"""Publish verified facility report links from the saved inspection metadata."""
from collections import Counter, defaultdict
from html import escape as h
from urllib.parse import urlencode

from inspections import NS_INDEX, ON_PORTAL, identity
from search_metadata import add_search_metadata

# Keep both publisher links. This observation applies only to these exact files on the checked date.
HILLSIDE_PDFS = {
    'https://notices.novascotia.ca/files/care-facility-report/hillside-pines-home-special-care-society-october-2022.pdf',
    'https://notices.novascotia.ca/files/care-facility-report/hillside-pines-home-special-care-society-october-2022_0.pdf',
}


def attach(records, snapshot):
    homes = {}
    for r in records:
        home = snapshot['homes'].get(r['id'])
        if not home or home['identity'] != identity(r):
            continue
        code = r['id'].lower()
        r['inspection_path'] = 'inspections/' + code + '/'
        latest = home['reports'][0]
        r['details'].pop('Inspection findings',None)
        r['details']['Latest linked report date' if r['province']=='ON' else 'Latest linked report month'] = latest['period']
        r['details']['Inspection report source'] = home['source']
        homes[code] = (r,home)
    return homes


def report_item(report, province, suffix=""):
    date_label = 'Report month' if province == 'NS' else 'Provincial listing date'
    facts = [f'{date_label} {h(report["period"])}']
    for key,label in [('published','Published'), ('issued','Report issued'),('number','Inspection number'),('onsite','Onsite visit dates')]:
        if value := report.get(key):
            facts.append(label+' '+h(value))
    if report.get('followup_type'):
        facts.append('The report identifies the inspection type as follow-up.')
    label = h(report['period']) + ' · ' + h(report['label']) + (' (PDF)' if province=='NS' else '') + suffix
    return f'<li><a href="{h(report["url"],quote=True)}">{label}</a><p>{" · ".join(facts)}</p></li>'


def publish(out, tool, homes, snapshot, directories, records):
    base = tool['url']+'inspections/'
    related = ('<p><a href="https://coolcode.ca/carecompass/">Care Compass</a> · '
               '<a href="https://coolcode.ca/field-notes/schools-care-homes-and-trade-licences/">Reading care home directories</a></p>')
    urls = []
    def write(code,title,description,body,heading=None):
        prefix = '../../' if code else '../'
        route = base + (code + '/' if code else '')
        folder = out/'inspections'/code
        folder.mkdir(parents=True, exist_ok=True)
        html = (f'<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{h(title)} · CareHomeAtlas</title><meta name="description" content="{h(description,quote=True)}">'
                f'<link rel="icon" type="image/svg+xml" href="{prefix}favicon.svg"><link rel="stylesheet" href="{prefix}style.css?v=home"><script defer src="/assets/tool-finder.js" referrerpolicy="no-referrer"></script></head><body data-tool-id="carehomeatlas"><header>'
                f'<a href="{prefix}">CareHomeAtlas</a><a href="https://coolcode.ca/">CoolCode</a></header><main>'
                f'{heading or f"<h1>{h(title)}</h1><p>{h(description)}</p>"}{body}{related}</main></body></html>')
        (folder/'index.html').write_text(add_search_metadata(html,dict(tool,title=title,description=description,url=route)))
        urls.append('https://coolcode.ca'+route)
    lists = defaultdict(list)
    for code,(r,home) in sorted(homes.items(),key=lambda item:item[1][0]['name'].casefold()):
        province, name, community = r['province'], r['name'], r['community']
        title = f'{name} inspection reports in {community}, {province}'
        reports = home['reports']
        date_note = ('Nova Scotia identifies the report by month. The publication date is when the province posted the report.'
                     if province=='NS' else 'The provincial listing date identifies a report. Onsite visit dates are shown separately when stated in the document.')
        query = urlencode({'province':province,'query':name})
        periods = Counter(item['period'] for item in reports)
        seen = Counter()
        years = defaultdict(list)
        for item in reports:
            period = item['period']
            seen[period] += 1
            suffix = f' · Link {seen[period]} of {periods[period]}' if periods[period] > 1 else ''
            years[period[:4]].append(report_item(item, province, suffix))
        duplicate_note = ''
        if HILLSIDE_PDFS.issubset({item['url'] for item in reports}):
            duplicate_note = ('<p>The province lists two October 2022 links. Both returned the same PDF '
                              'when CoolCode compared the files on December 6, 2026. Both links remain below.</p>')
        jumps = ''.join(f'<a href="#reports-{h(year)}">{h(year)} ({len(items)})</a>' for year,items in years.items())
        sections = ''.join(f'<section id="reports-{h(year)}"><h3>{h(year)}</h3><ul>{"".join(items)}</ul></section>' for year,items in years.items())
        latest = reports[0]
        label = 'Report month' if province == 'NS' else 'Provincial listing date'
        checked = h(snapshot["checked_at"][:10])
        heading = (f'<p class="eyebrow">{h(community)} · {h(province)} · Inspections</p><h1>{h(name)}</h1>'
                   f'<p>{h(r["address"])}, {h(community)} · {h(r["kind"])}</p>')
        body = (f'<div class="latest"><h2>Latest linked report</h2>'
                f'<p>{label} · <strong>{h(latest["period"])}</strong></p>'
                f'<div class="links"><a class="button primary" href="{h(latest["url"],quote=True)}">Open report{" (PDF)" if province=="NS" else ""}</a>'
                f'<a href="{h(home["source"],quote=True)}">Check the provincial directory</a></div>'
                f'<p class="source-date">Links checked {checked}</p></div>'
                f'<p><a href="../../?{h(query)}#search">View this care home in the directory</a> · <a href="../">Other homes with linked reports</a></p>'
                f'<h2>Reports by year ({len(reports)} {"link" if len(reports)==1 else "links"})</h2>'
                f'<nav class="report-years" aria-label="Reports by year">{jumps}</nav>'
                f'<p>{date_note}</p>{duplicate_note}'
                '<p>Read each report for findings and follow-up. Report counts do not measure care quality.</p>'
                f'<div class="report-list">{sections}</div>'
                f'<p><a href="{h(home["source"],quote=True)}">Provincial reports directory</a></p>')
        write(code,title,f'Browse {len(reports)} inspection {"link" if len(reports)==1 else "links"} for {name} in {community}, {province}, by year. The latest linked report is dated {latest["period"]}.',body,heading)
        lists[province].append(f'<li><a href="./{code}/">{h(name)}</a> · {h(community)}</li>')
    sections = ''.join(f'<section><h2>{label} ({len(lists[code])})</h2><ul>{"".join(lists[code])}</ul></section>'
                       for code,label in [('NS','Nova Scotia'),('ON','Ontario')])
    directory_only = [r for r in records if r['id'] in directories and not r.get('inspection_path')]
    if directory_only:
        links = ''.join(f'<li><a href="{h(directories[r["id"]]["url"], quote=True)}">{h(r["name"])}</a> · {h(r["community"])}</li>' for r in directory_only)
        sections += (f'<section><h2>More Ontario homes with verified regulator directories ({len(directory_only)})</h2>'
                     '<p>These links open the facility’s provincial report list. Each matched the current name, street address and postal code. '
                     'Individual documents and dates for these additional homes are available on the provincial site.</p>'
                     f'<ul>{links}</ul></section>')
    write('','Care home inspection reports in Nova Scotia and Ontario',
          'Find the regulator’s inspection documents for a matched care home, with published dates and direct report links.',
          f'<p>Nova Scotia matches require the facility name, town and civic number. The Ontario selection uses confirmed public home identifiers and checks the name, street address and postal code. '
          f'Other facilities may have reports in the <a href="{NS_INDEX}">Nova Scotia index</a> or <a href="{ON_PORTAL}">Ontario portal</a>.</p>{sections}')
    return urls


def attach_directories(records, directories):
    for r in records:
        bridge = directories.get(r['id'])
        if bridge:
            r['inspection_directory'] = bridge['url']
            r['details']['Official inspection directory checked'] = bridge['date']
            r['details']['Official inspection directory'] = bridge['url']


def status(snapshot, homes, directories, bridge):
    ns = [home for _,(r,home) in homes.items() if r['province']=='NS']
    on = [home for _,(r,home) in homes.items() if r['province']=='ON']
    document_ids={r['id'] for r,_ in homes.values() if r['province']=='ON'}
    return dict(checked_at=snapshot['checked_at'], ns_feed_updated=snapshot['ns_feed_updated'],
                matched_homes=len(homes), on_document_homes=len(on), ns_document_homes=len(ns),
                on_documents=sum(len(h['reports']) for h in on), ns_documents=sum(len(h['reports']) for h in ns),
                on_directory_homes=len(directories), on_directory_only_homes=len(set(directories)-document_ids),
                on_all_linked_homes=len(set(directories)|document_ids), directory_checked_at=bridge.get('checked_at'))
