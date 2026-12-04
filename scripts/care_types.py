"""Build a care-type guide and working directory filters from the selected capture."""
from collections import Counter
from html import escape as h
from urllib.parse import urlencode

from search_metadata import add_search_metadata


def results(label, **filters):
    query = h(urlencode(filters))
    return f'<a class="type-choice" href="../?{query}#result-count">{h(label)}</a>'


def province_card(code, name, records):
    # The two BC files overlap and use slightly different capitalisation.
    # Separate their links so each total opens the precise source selection.
    counts = Counter((r['kind'], r['source_id'] if code == 'BC' else '') for r in records)
    links = []
    for (kind, directory), count in sorted(counts.items()):
        filters = dict(province=code, kind=kind)
        if directory:
            filters['directory'] = directory
        label = kind + {'bc-care': ' · historical 2022 registry',
                        'bc-advocate': ' · Seniors Advocate'}.get(directory, '')
        links.append(results(f'{label} ({count:,})', **filters))
    return f'<article class="record"><h3>{h(name)}</h3>{"".join(links)}</article>'


def publish(out, tool, records, checked, names):
    route = tool['url'] + 'care-types/'
    title = 'Retirement home or nursing home?'
    description = ('Compare retirement living, residential care and nursing homes in Nova Scotia. '
                   'See which types each Canadian directory covers and open the matching records.')
    cards = ''.join(province_card(p, names.get(p, p), [r for r in records if r['province'] == p])
                    for p in sorted({r['province'] for r in records}, key=lambda p: names.get(p, p)))
    ns = [r for r in records if r['province'] == 'NS']
    matched = any('berkeley' in r['name'].casefold() for r in ns)
    finding = (results('Check Nova Scotia names containing Berkeley', province='NS', query='Berkeley')
               if matched else f'None of the {len(ns):,} Nova Scotia records in this snapshot has “Berkeley” in its name.')
    halifax = results('Browse Halifax care records', province='NS', community='Halifax')
    ontario = results('Explore licensed retirement homes in Ontario', province='ON', kind='Licensed Retirement Home')
    page = f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} Compare provincial care directories · CoolCode</title>
<meta name="description" content="{h(description)}"><link rel="stylesheet" href="../style.css">
<link rel="icon" href="../favicon.svg"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body data-tool-id="carehomeatlas"><header><a class="brand" href="../">CareHomeAtlas</a>
<nav><a href="#coverage">Browse by province</a><a href="../inspections/">Inspections</a><a href="https://coolcode.ca/">CoolCode</a></nav></header>
<main><p class="eyebrow">Understanding the directory</p><h1>{title}</h1>
<p class="intro">“Care home” is a broad label here. Retirement residences can offer independent apartments with optional help. A nursing home provides ongoing nursing care. The categories and services vary by province.</p>
<div class="results">
<article class="record" id="halifax"><h2>Where does The Berkeley fit?</h2>
<p>In Halifax, <a href="https://www.theberkeley.com/services-amenities/lifestyle-and-stages/independent-living">The Berkeley</a> describes independent retirement living. Residents can arrange <a href="https://www.theberkeley.com/services-amenities/lifestyle-and-stages/supportive-living">additional support</a>. Check the <a href="https://www.theberkeley.com/locations">residence locations</a> and ask which services the rent covers.</p>
<p>{finding} The provincial file covers two long-term care categories. An independent retirement residence can fall outside both categories.</p>
<p>Ontario publishes a separate category for licensed retirement homes, so you can search for those here.</p>{ontario}</article>
<article class="record"><h2>What does Nova Scotia list?</h2>
<p><strong>Residential care facilities</strong> offer supervision and personal help with daily tasks such as dressing. Residents must be able to evacuate on their own in an emergency.</p>
<p><strong>Nursing homes</strong> provide nursing and personal care around the clock. Some locations offer both types and appear under a combined label.</p>
<p>Read <a href="https://novascotia.ca/dhw/ccs/long-term-care.asp">Nova Scotia’s care and admission guide</a>. Continuing Care handles assessments and applications at <a href="tel:+18002257225">1-800-225-7225</a>.</p>{halifax}</article>
</div>
<h2 id="coverage">What can I search in each province?</h2>
<p>Choose a category to see every matching record. The snapshot check date is {h(checked[:10])}. Each source has its own edition date. Counts describe directory entries. The BC files can overlap. See <a href="../#sources">sources and dates</a>.</p>
<div class="results">{cards}</div>
<h2>What to ask a residence</h2>
<p>Who is available overnight? Is help with medication included? What costs extra? If care needs change, can the resident stay? Confirm current services, eligibility, prices and vacancies directly.</p>
<a href="../">Return to the directory</a></main></body></html>"""
    folder = out / 'care-types'
    folder.mkdir()
    (folder / 'index.html').write_text(add_search_metadata(
        page, dict(tool, url=route, title=title, description=description)), encoding='utf-8')
    return 'https://coolcode.ca' + route
