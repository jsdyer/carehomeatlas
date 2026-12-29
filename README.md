# CareHomeAtlas

Search care directories across all ten provinces and compare homes by community, care type and published services.

Live: https://coolcode.ca/carehomeatlas/

<!-- coolcode:guide -->
Replace the Halifax example to search across provinces. Explicit province choices stay selected. Enter a published street address, such as 14407 McQueen Road, or a postal area such as T5N. Postal searches match the beginning of a listed postal code. Try Edmonton for Alberta continuing care and seniors lodge listings, Regina for Saskatchewan special care homes, or St. John’s for Newfoundland and Labrador’s dated directory. Check the province-specific coverage note beside the filters. The Saskatchewan index identifies posted report links, whose availability can change.
Open the care types guide to see why a Halifax retirement residence such as The Berkeley can fall outside the Nova Scotia directory. Choose a province and care category to see the matching records. Start with Halifax or choose a province to browse its communities. Changing location clears the suggested city and keeps text you typed yourself. Add up to six records to compare. Reopening the shortlist uses the homes saved in that browser. Exported CSVs retain source links, editions and retrieval times. Assisted living, retirement residences and long-term care provide different services. Published beds or units are capacity, not vacancies. These directories do not measure care quality or establish eligibility. In BC, use the directory filter to open newer Seniors Advocate profiles or browse the separate historical 2022 registry. Counts include separate records for overlapping homes. Try Montréal for Québec facilities with a CHSLD long-term care mission, Moncton for licensed nursing homes or Charlottetown for public nursing homes. PEI excludes private homes.
Use the Manitoba region filter to include every published community within a health authority, including Winnipeg neighbourhoods. Compare reported beds, language and licence status, and consult Manitoba Health for standards reviews.
Browse individual provincial inspection reports linked to a verified facility record. Nova Scotia report months, publication dates, and Ontario report dates are identified separately.
<!-- /coolcode:guide -->

You can start typing while the directory loads. A search entered before the records arrive takes priority over the example and any search text in the link. A province specified in the link stays selected.

## Use the tool

The search box starts empty above a labelled Halifax example. Typing replaces the example and searches across provinces. **Filters** opens the regional and care options and the place examples. A home’s name links to its specific record. These links use `?query=<record ID>&exact=1#result-count` to keep similar identifiers separate. Editing the search switches back to normal matching. **Directory details** expands the full published fields. Open **Shortlist · Compare · Share · Export** for saved homes, comparisons, print, CSV and share links.

Names, care types, addresses and health regions come directly from the loaded search index while the remaining details load. Inspection pages lead with the latest linked document and distinguish Nova Scotia’s report month from Ontario’s provincial listing date. The year links still open the corresponding sections.

Search freely within the imported records by name, community, postal code or record number. Postal codes work with or without a space. Select a linked phone number to call a home. Filter care types and services; accents are optional. Examples are editable. Compare up to six entries, export the complete filtered selection, print, or copy a search URL. Shortlist identifiers remain in namespaced browser storage; the URL contains filters but not the shortlist. Source links open official websites. There are no accounts, paid rankings or ads.

## Sources and meanings

- **Alberta** — [Assisted Living Navigation Portal](https://alnavigator.alberta.ca/). The public map query covers the province. This index keeps entries with positive Type A, B, B secure, C or seniors lodge capacity. The source also includes other supportive living arrangements. These alone do not qualify for this selection. A site can offer more than one category. Search the provincial portal by home name and consult [Assisted Living Alberta](https://www.assistedlivingalberta.ca/page14274.aspx) for care definitions. Vacancy counts are excluded.
- **Saskatchewan** — [Ministry of Health special care home inspection index](https://www.saskatchewan.ca/government/government-structure/ministries/health/other-reports/special-care-home-inspections). Name, community, address and whether the index lists a report link. Download availability varies. Search the provincial index by name. Personal care homes have a separate register.
- **Newfoundland and Labrador** — [Provincial long-term care listings](https://www.gov.nl.ca/seniors/seniors-health-care/long-term-care-services/). The edition printed in the PDF is shown with each listing. Some health centres offer multiple services and a listing can group several residences. A fresh download can still describe an older directory.

These three additions index factual fields and link to the public directories. Their publishers retain rights to the source material. No report text, photographs or facility descriptions are reproduced.

- **BC Office of the Seniors Advocate** — [Directory and reporting periods](https://www.seniorsadvocatebc.ca/long-term-care-directory/). The factual index links to each provincial profile. It covers publicly subsidized long-term care and assisted living. Profile text and indicators stay on the publisher’s site. The office retains its rights. The separate 2022 registry includes private residences. The same home can occur under multiple care types or in both sources.
- **Québec** — © Gouvernement du Québec, Ministère de la Santé et des Services sociaux. [M02 installations](https://www.donneesquebec.ca/recherche/dataset/fichiers-cartographiques-m02-des-installations-et-etablissements), adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). CoolCode selects the CHSLD mission, reformats fields and groups results by municipality and health region. A facility can have multiple missions. Names remain in French.
- **New Brunswick** — Contains information from the Nursing Home Services Branch [licensed nursing home directory](https://gnb.socrata.com/datasets/efvh-czff), under the Open Government Licence – New Brunswick. Reported language, beds, telephone and region refer to that edition.
- **Prince Edward Island** — Contains information from [Health PEI OD0050](https://data.princeedwardisland.ca/datasets/0f90d991469e40ed8fcba35ee0ec62da/about) under the [Open Government Licence – Prince Edward Island](https://www.princeedwardisland.ca/en/information/finance/open-government-licence-prince-edward-island). Only public nursing homes are included. The layer’s edit date can be much older than the daily check.
- **Assisted Living Residences** — https://catalogue.data.gov.bc.ca/dataset/assisted-living-residences — Open Government Licence - British Columbia. August 2022 CSV — historical. This downloadable CSV has not changed since 2022-08-05. It is an older reference directory, not proof of current registration. Use the current BC register before relying on a record.
- **Nova Scotia long-term care and residential care facilities** — https://data.novascotia.ca/Health-and-Wellness/Long-term-Care-and-Residential-Care-Facilities/x76a-axw2 — Nova Scotia Open Government Licence. Publisher-maintained directory. Beds and respite beds are reported separately; they do not describe current vacancies or waiting times.
- **Ontario Ministry of Health service provider locations** — https://geohub.lio.gov.on.ca/datasets/e1e5983c59ff497baddf75f1d2bb4add_26/explore — Open Government Licence – Ontario. Planning directory; individual source effective dates retained. Long-term care homes and licensed retirement homes only. Locations are for planning, not navigation. The source does not include inspection findings, beds, vacancies or operator names. Follow the official directories for current reports.
- **Manitoba licensed personal care homes** — Manitoba Health’s [facility layer](https://geoportal.gov.mb.ca/datasets/manitoba::manitoba-licence-personal-care-homes) supplies names, facility keys, communities, health regions, addresses, telephone numbers, operators, language, beds and licence status. Beds describe recorded capacity. Use the [province’s standards review index](https://www.gov.mb.ca/health/pchinfo.html) for review records. Names of Winnipeg communities follow the source. Contains public sector information licensed under the [Manitoba Open Data Licence](https://www.gov.mb.ca/legal/copyright.html).

The source files are normalized with their provenance. Original raw binaries are not redistributed. Source-specific rights and attribution apply to individual JSON and CSV entries; data licences do not confer rights to third-party names, logos or endorsements. This service is independent of the publishers and is not endorsed by them. No inspection findings, enrolment availability, waiting times, rankings or expiry dates are inferred from absent fields.

## Refresh and publish

Use Python 3.12+ and Node 24+. The offline build needs no additional packages. Refreshing the BC public directory and Ontario inspection links uses Playwright and Chromium. The Newfoundland and Labrador import uses pypdf to read the provincial PDF. Both are in the refresh requirements.

```sh
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
```

The build is offline and uses `web/data/latest.json`. `pages.yml` publishes the saved files on main pushes. On the daily schedule or manual dispatch on main it imports the directories, validates completeness and checks count drops before replacing the capture. Any source failure stops publication; the last successful deployment retains its original dates. A successful refresh records the validated normalized snapshot with the GitHub Actions bot identity. Git history retains older captures; builds derive coverage from the chosen capture rather than the present source list.

Enable GitHub Pages with GitHub Actions as its source. Publish only `dist/`; no CNAME belongs here. The scheduled workflow is covered by the generated separate schedule guard and the hub's independently operated watchdog.

The directory collector verifies the Nova Scotia and New Brunswick dataset IDs, licences, edition timestamps and full row counts against provincial metadata before and after download. If a directory is incomplete or changes during collection, the previous snapshot remains available. The collector keeps the two BC sources separate. The Seniors Advocate index uses the public profile number as its key and checks the displayed total. The older file keeps its original IDs for saved shortlists. Québec uses the installation code. New Brunswick keys combine name, street and municipality, and PEI keys use the public home name and community. A rename can therefore change an ID. Registry membership, licence status and inspection outcomes cannot be inferred across sources.

## Care types and coverage

The [care types guide](https://coolcode.ca/carehomeatlas/care-types/) builds counts and linked filters from each capture. The Berkeley illustrates independent retirement living using its own public description. It is an example, with no separate provider feed, listing, ranking or endorsement. The build checks whether any Nova Scotia record name contains Berkeley. Review the links, admission guidance and care descriptions in `scripts/care_types.py` and the province hints in `web/app.mjs` when categories or official guidance change. The provincial source and provider descriptions are linked separately.

## Expand or customize

Edit `config.json`: `presets` accepts `[label, query, province, optional health region, optional exact community]`; `guide_places` accepts `[province, exact source community]`. For example add `["BC", "Kelowna"]` for an imported BC directory. Extra guide places need only an offline rebuild; unknown places generate no empty pages. `page_size`, `chunk_size` and `max_shortlist` control the interface and data downloads. Filters and counts come from the capture, not the example list.

The Alberta importer uses the public map’s bounding-box query in scripts/provincial.py, selecting factual fields only. The Saskatchewan importer checks its count against the page and flags ambiguous addresses for review. The Newfoundland and Labrador importer requires a dated edition, a zone and a readable location for each listing. A changed source layout must pass validation before replacing saved data.

To add a province, review its licence and schema, add a source entry (`id`, `kind`, URL or CKAN API/resource ID, title, licence, edition, note, minimum), implement that `kind` in `scripts/refresh.py`, and add parser fixtures. Run the refresh command above and review the resulting coverage before pushing. When changing a source resource, update its edition and notes. A deliberate large registry change requires reviewing `minimum_retained_fraction` rather than bypassing failed validation.

## Search discovery

The offline build writes factual community pages, complete per-community CSVs, canonicals and `sitemap.xml`. The root directory links to every emitted guide. Pages show at most 40 records with an explicit total and links to the full search/export. No arbitrary query permutations or saved personal shortlists enter the sitemap. Related tools and the shared field note explain the source distinctions.

## Checks

Node tests cover filtering, licence-number normalization, safe links and spreadsheet-safe exports. Python tests cover source-specific meanings, completeness failure, stable IDs and real build outputs. `tests/browser_smoke.py` exercises search, comparison, exports and mobile layout in CI using test-only Playwright. See `data-sources.md` for field-level limitations.

## Inspection report coverage and refresh

The [Nova Scotia provincial index](https://novascotia.ca/dhw/ccs/ltc-inspection-reports/) publishes an Atom feed identifying facilities, report PDFs, report months and posting dates. The importer requires a single exact normalized facility name and town plus matching civic number. The [Ontario public portal](https://publicreports.mltc.gov.on.ca/) renders individual report links in the browser. Add a reviewed directory record ID and its official portal home code to `ontario_report_homes` in `config.json`. The importer opens only these public pages and checks the home name, street address and postal code. The latest report may identify its issue date, number and dates of onsite visits. No follow-up or resolution is inferred from the sequence of reports. Unknown or unmatched facilities continue to use their existing directory links.

Run `python -m pip install -r tests/browser-requirements.txt`, `python -m playwright install chromium` and `python scripts/inspections.py` after the facility refresh, then run the normal build. The scheduled Pages workflow runs the same steps and retains the verified capture. No key is required.

Ontario facility-directory matching is a separate, rotating check. `python scripts/ontario_directories.py --limit 30` takes candidate home codes from the province’s [historical open-data file](https://data.ontario.ca/dataset/42df36df-04a0-43a9-8ad4-fac5e0e22244), licensed under the Open Government Licence – Ontario. Only its identifiers are used. Each currently displayed ministry report directory must match exactly one current Ontario LTC record by normalized home name, street address and postal code. Portal-only homes offer the source link, without claims about particular reports. A changed directory identity or a verification older than 90 days hides the match. The daily Ontario workflow refreshes one batch. When it succeeds on main, Pages builds the saved directory links from main without repeating the national collection. Check the published directory_checked_at in data/inspection-status.json against the saved Ontario check time.

Inspection pages group provincial links by report year, keeping the publication date separate. Links with the same report period are numbered so visitors can distinguish the source files. The link count does not imply distinct inspections or findings.

The two Hillside Pines October 2022 URLs listed in `scripts/inspection_pages.py` returned identical PDF bytes on December 6, 2026 UTC (SHA-256 `efca92f831baa8e735aa2a2712855888245a93f50a81556ce641cbe77da56304`). To recheck, download both provincial links and compare their SHA-256 values. The dated note only appears while both URLs are listed.
