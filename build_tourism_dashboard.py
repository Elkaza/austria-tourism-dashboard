import csv
import html
import json
import math
import re
from collections import defaultdict
from pathlib import Path


SOURCE_DIR = Path("data/source").resolve()
OUT_DIR = Path(__file__).resolve().parent
WIDGET_DIR = OUT_DIR / "widgets"

FACT_FILE = SOURCE_DIR / "4-OGD_touextsai_Tour_HKL_1.csv"
MONTH_FILE = SOURCE_DIR / "1-OGD_touextsai_Tour_HKL_1_C-SDB_TIT-0.csv"
ORIGIN_FILE = SOURCE_DIR / "2-OGD_touextsai_Tour_HKL_1_C-C93-2.csv"
REGION_FILE = SOURCE_DIR / "3-OGD_touextsai_Tour_HKL_1_C-W96-0.csv"

WINTER_MONTHS = {11, 12, 1, 2, 3, 4}
SUMMER_MONTHS = {5, 6, 7, 8, 9, 10}

AUSTRIA_ORIGIN_CODES = {"01", "02", "70", "71", "72", "73", "74", "75", "76", "77"}
GERMANY_ORIGIN_CODES = {"12", "53", "80", "81", "82", "83", "84", "85"}


def clean_label(value):
    value = value or ""
    value = re.sub(r"\s*<[^>]+>", "", value)
    value = re.sub(r"\s*\([^)]*(beg\.|till|ab|bis)[^)]*\)", "", value, flags=re.I)
    value = value.replace("Ã¼", "ue").replace("Ã¶", "oe").replace("Ã¤", "ae")
    return " ".join(value.split()).strip()


def read_lookup(path):
    lookup = {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle, delimiter=";"):
            code = row["code"]
            label = clean_label(row.get("en_name") or row.get("name") or code)
            lookup[code] = label
    return lookup


def origin_group(code, origin_name):
    if code in AUSTRIA_ORIGIN_CODES:
        return "Austria"
    if code in GERMANY_ORIGIN_CODES:
        return "Germany"
    replacements = {
        "Switzerland and Liechtenstein": "Switzerland/Liechtenstein",
        "United Kingdom, Ireland": "UK/Ireland",
        "Czech Republic": "Czechia",
        "Republic of Korea": "South Korea",
        "United States of America": "United States",
        "Czech Rep.": "Czechia",
        "Saudi-Arabien": "Saudi Arabia",
        "Ver.Arabische Emirate (VAE)": "United Arab Emirates",
    }
    return replacements.get(origin_name, origin_name)


def season_for(month, year):
    if month in WINTER_MONTHS:
        season_year = year + 1 if month in {11, 12} else year
        return "Winter", season_year
    return "Summer", year


def season_label(season, season_year):
    if season == "Winter":
        return f"Winter {season_year - 1}/{str(season_year)[-2:]}"
    return f"Summer {season_year}"


def pct(part, whole):
    return 0 if whole == 0 else part / whole * 100


def fmt_m(value):
    return f"{value / 1_000_000:.1f}m"


def fmt_pct(value):
    return f"{value:+.1f}%"


def safe_id(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def svg_card(title, subtitle, body, width=760, height=420):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{html.escape(title)}">
  <rect width="{width}" height="{height}" rx="18" fill="#ffffff"/>
  <text x="28" y="42" font-family="Inter, Arial, sans-serif" font-size="24" font-weight="800" fill="#172033">{html.escape(title)}</text>
  <text x="28" y="70" font-family="Inter, Arial, sans-serif" font-size="13" fill="#637083">{html.escape(subtitle)}</text>
  {body}
</svg>"""


def bar_chart(title, subtitle, rows, color="#c9202f", compare_color="#5a89b8"):
    width, height = 760, 430
    left, top, chart_w, row_h = 190, 105, 500, 36
    max_value = max(row["value"] for row in rows) or 1
    parts = []
    for idx, row in enumerate(rows):
        y = top + idx * row_h
        bar_w = row["value"] / max_value * chart_w
        parts.append(f'<text x="28" y="{y + 19}" font-family="Inter, Arial, sans-serif" font-size="13" font-weight="700" fill="#172033">{html.escape(row["name"])}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{chart_w}" height="18" rx="9" fill="#e9eef5"/>')
        parts.append(f'<rect x="{left}" y="{y}" width="{bar_w:.1f}" height="18" rx="9" fill="{color if idx < 3 else compare_color}"/>')
        parts.append(f'<text x="{left + bar_w + 8:.1f}" y="{y + 14}" font-family="Inter, Arial, sans-serif" font-size="12" fill="#455064">{html.escape(row["label"])}</text>')
    return svg_card(title, subtitle, "\n  ".join(parts), width, height)


def paired_region_chart(rows, winter_label, summer_label):
    width, height = 760, 430
    left, top, chart_w, row_h = 190, 100, 500, 34
    max_value = max(max(row["winter"], row["summer"]) for row in rows) or 1
    parts = [
        f'<text x="{left}" y="84" font-family="Inter, Arial, sans-serif" font-size="12" font-weight="800" fill="#315f8f">{html.escape(winter_label)}</text>',
        f'<text x="{left + 190}" y="84" font-family="Inter, Arial, sans-serif" font-size="12" font-weight="800" fill="#2e7d57">{html.escape(summer_label)}</text>',
    ]
    for idx, row in enumerate(rows):
        y = top + idx * row_h
        winter_w = row["winter"] / max_value * chart_w
        summer_w = row["summer"] / max_value * chart_w
        parts.append(f'<text x="28" y="{y + 19}" font-family="Inter, Arial, sans-serif" font-size="13" font-weight="700" fill="#172033">{html.escape(row["region"])}</text>')
        parts.append(f'<rect x="{left}" y="{y - 1}" width="{winter_w:.1f}" height="12" rx="6" fill="#315f8f"/>')
        parts.append(f'<rect x="{left}" y="{y + 15}" width="{summer_w:.1f}" height="12" rx="6" fill="#2e7d57"/>')
        parts.append(f'<text x="{left + chart_w + 12}" y="{y + 18}" font-family="Inter, Arial, sans-serif" font-size="12" fill="#455064">{fmt_pct(row["advantage_pct"])}</text>')
    return svg_card("Regional season profile", "Overnight stays by Austrian federal state, latest complete seasons; right labels show summer vs winter", "\n  ".join(parts), width, height)


def line_chart(title, subtitle, rows):
    width, height = 760, 430
    left, top, chart_w, chart_h = 70, 98, 620, 255
    values = [value for row in rows for value in (row["winter"], row["summer"])]
    min_v, max_v = min(values), max(values)
    pad = (max_v - min_v) * 0.12 or 1
    min_v = max(0, min_v - pad)
    max_v += pad

    def x_for(index):
        return left + index / (len(rows) - 1) * chart_w

    def y_for(value):
        return top + (max_v - value) / (max_v - min_v) * chart_h

    winter_points = " ".join(f"{x_for(i):.1f},{y_for(row['winter']):.1f}" for i, row in enumerate(rows))
    summer_points = " ".join(f"{x_for(i):.1f},{y_for(row['summer']):.1f}" for i, row in enumerate(rows))
    parts = [
        f'<line x1="{left}" y1="{top + chart_h}" x2="{left + chart_w}" y2="{top + chart_h}" stroke="#d9e1ea"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + chart_h}" stroke="#d9e1ea"/>',
        f'<polyline points="{winter_points}" fill="none" stroke="#315f8f" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<polyline points="{summer_points}" fill="none" stroke="#2e7d57" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>',
        '<circle cx="586" cy="71" r="6" fill="#315f8f"/><text x="600" y="76" font-family="Inter, Arial, sans-serif" font-size="13" font-weight="700" fill="#172033">Winter</text>',
        '<circle cx="660" cy="71" r="6" fill="#2e7d57"/><text x="674" y="76" font-family="Inter, Arial, sans-serif" font-size="13" font-weight="700" fill="#172033">Summer</text>',
    ]
    for i, row in enumerate(rows):
        if i % 2 == 0 or i == len(rows) - 1:
            parts.append(f'<text x="{x_for(i) - 16:.1f}" y="382" font-family="Inter, Arial, sans-serif" font-size="11" fill="#637083">{row["year"]}</text>')
    for tick in range(4):
        value = min_v + (max_v - min_v) * tick / 3
        y = y_for(value)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + chart_w}" y2="{y:.1f}" stroke="#edf1f6"/>')
        parts.append(f'<text x="18" y="{y + 4:.1f}" font-family="Inter, Arial, sans-serif" font-size="11" fill="#637083">{fmt_m(value)}</text>')
    return svg_card(title, subtitle, "\n  ".join(parts), width, height)


def make_dashboard_html(context, widgets):
    interactive_json = json.dumps(context["interactive"], ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Austria Summer Tourism Dashboard</title>
  <style>
    :root {{
      --ink: #172033;
      --muted: #637083;
      --line: #d9e1ea;
      --paper: #f5f7fa;
      --winter: #315f8f;
      --summer: #2e7d57;
      --blue: #315f8f;
      --gold: #c38a22;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      color: var(--ink);
      background: linear-gradient(180deg, #f8fafc 0%, #eef3f8 100%);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    .page {{
      width: min(1480px, 100%);
      margin: 0 auto;
      padding: 28px;
    }}
    header {{
      display: grid;
      grid-template-columns: 1.5fr .9fr;
      gap: 20px;
      align-items: stretch;
      min-height: 190px;
      margin-bottom: 18px;
    }}
    .hero, .note, .panel, .kpi {{
      background: rgba(255,255,255,.94);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 16px 38px rgba(23,32,51,.08);
    }}
    .hero {{
      padding: 26px 30px;
      position: relative;
      overflow: hidden;
    }}
    .hero:after {{
      content: "";
      position: absolute;
      right: 0;
      bottom: 0;
      width: 42%;
      height: 100%;
      background:
        linear-gradient(140deg, transparent 30%, rgba(46,125,87,.13) 31% 48%, transparent 49%),
        linear-gradient(26deg, transparent 42%, rgba(195,138,34,.16) 43% 60%, transparent 61%);
      pointer-events: none;
    }}
    .eyebrow {{
      color: var(--winter);
      font-size: 13px;
      font-weight: 800;
      letter-spacing: .08em;
      text-transform: uppercase;
      margin-bottom: 10px;
    }}
    h1 {{
      font-size: clamp(36px, 5vw, 68px);
      line-height: .96;
      margin: 0 0 16px;
      letter-spacing: 0;
      max-width: 760px;
    }}
    .hero p {{
      color: var(--muted);
      font-size: 18px;
      line-height: 1.45;
      margin: 0;
      max-width: 790px;
    }}
    .note {{
      padding: 22px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      justify-content: center;
    }}
    .note strong {{ font-size: 20px; }}
    .note p {{ margin: 0; color: var(--muted); line-height: 1.45; }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }}
    .kpi {{ padding: 18px; min-height: 126px; }}
    .kpi .label {{ color: var(--muted); font-weight: 700; font-size: 13px; }}
    .kpi .value {{ font-size: 34px; font-weight: 850; margin-top: 10px; }}
    .kpi .sub {{ color: var(--muted); margin-top: 8px; font-size: 13px; line-height: 1.35; }}
    main {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
    }}
    .panel {{ padding: 0; overflow: hidden; }}
    .panel svg {{ width: 100%; height: auto; display: block; }}
    .insights {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      margin-top: 18px;
    }}
    .insight {{
      border-left: 5px solid var(--winter);
      padding: 16px 18px;
      background: #fff;
      border-radius: 8px;
      border-top: 1px solid var(--line);
      border-right: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
    }}
    .insight:nth-child(2) {{ border-left-color: var(--blue); }}
    .insight:nth-child(3) {{ border-left-color: var(--gold); }}
    .insight h2 {{ font-size: 16px; margin: 0 0 8px; }}
    .insight p {{ color: var(--muted); line-height: 1.45; margin: 0; }}
    .interactive {{
      margin-top: 18px;
      padding: 22px;
      background: #fff;
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 16px 38px rgba(23,32,51,.08);
    }}
    .interactive-head {{
      display: flex;
      justify-content: space-between;
      gap: 18px;
      align-items: start;
      margin-bottom: 18px;
    }}
    .interactive h2 {{
      margin: 0 0 6px;
      font-size: 24px;
    }}
    .interactive p {{
      margin: 0;
      color: var(--muted);
      line-height: 1.45;
    }}
    .filters {{
      display: grid;
      grid-template-columns: repeat(2, minmax(220px, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    label {{
      display: grid;
      gap: 7px;
      color: var(--muted);
      font-size: 13px;
      font-weight: 800;
    }}
    select {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 10px 12px;
      background: #fff;
      color: var(--ink);
      font: inherit;
    }}
    .filter-grid {{
      display: grid;
      grid-template-columns: .9fr 1.1fr;
      gap: 16px;
      align-items: stretch;
    }}
    .filter-card {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
      min-height: 190px;
    }}
    .filter-card h3 {{
      margin: 0 0 10px;
      font-size: 17px;
    }}
    .filter-number {{
      font-size: 32px;
      line-height: 1;
      font-weight: 850;
      margin: 10px 0 8px;
    }}
    .filter-sub {{
      color: var(--muted);
      font-size: 13px;
      line-height: 1.35;
    }}
    .mini-bars {{
      display: grid;
      gap: 14px;
      align-content: center;
    }}
    .mini-row {{
      display: grid;
      grid-template-columns: 86px 1fr 72px;
      gap: 10px;
      align-items: center;
      font-size: 13px;
      font-weight: 800;
    }}
    .mini-track {{
      height: 16px;
      border-radius: 999px;
      background: #e9eef5;
      overflow: hidden;
    }}
    .mini-fill {{
      height: 100%;
      border-radius: 999px;
      width: 0;
      transition: width .2s ease;
    }}
    .mini-fill.summer {{ background: var(--summer); }}
    .mini-fill.winter {{ background: var(--winter); }}
    footer {{
      margin-top: 14px;
      color: var(--muted);
      font-size: 12px;
    }}
    @media (max-width: 980px) {{
      .page {{ padding: 16px; }}
      header, main, .insights {{ grid-template-columns: 1fr; }}
      .kpis {{ grid-template-columns: 1fr 1fr; }}
      .interactive-head, .filter-grid {{ grid-template-columns: 1fr; display: grid; }}
    }}
    @media (max-width: 560px) {{
      .kpis {{ grid-template-columns: 1fr; }}
      .filters {{ grid-template-columns: 1fr; }}
      h1 {{ font-size: 38px; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <header>
      <section class="hero">
        <div class="eyebrow">Austrian National Tourist Office</div>
        <h1>Summer is Austria's overnight-stay engine.</h1>
        <p>{html.escape(context["hero_message"])}</p>
      </section>
      <aside class="note">
        <strong>Story position: promote summer tourism</strong>
        <p>{html.escape(context["method_note"])}</p>
      </aside>
    </header>

    <section class="kpis">
      <div class="kpi"><div class="label">Summer overnight stays</div><div class="value">{context["summer_total_m"]}</div><div class="sub">{html.escape(context["summer_label"])}</div></div>
      <div class="kpi"><div class="label">Winter overnight stays</div><div class="value">{context["winter_total_m"]}</div><div class="sub">{html.escape(context["winter_label"])}</div></div>
      <div class="kpi"><div class="label">Summer advantage</div><div class="value">{context["advantage_m"]}</div><div class="sub">{context["advantage_pct"]} more overnight stays than winter</div></div>
      <div class="kpi"><div class="label">Lead region</div><div class="value">{html.escape(context["lead_region"])}</div><div class="sub">{context["lead_region_share"]} of summer overnights</div></div>
    </section>

    <main>
      <section class="panel">{widgets["season_compare"]}</section>
      <section class="panel">{widgets["origins"]}</section>
      <section class="panel">{widgets["regions"]}</section>
      <section class="panel">{widgets["trend"]}</section>
    </main>

    <section class="interactive">
      <div class="interactive-head">
        <div>
          <h2>Interactive market explorer</h2>
          <p>Filter an origin market or an Austrian region to compare summer and winter overnight stays directly.</p>
        </div>
        <p><strong>Current story:</strong> summer leads nationally, but the filters show where individual markets and regions behave differently.</p>
      </div>
      <div class="filters">
        <label for="origin-filter">Country of origin
          <select id="origin-filter"></select>
        </label>
        <label for="region-filter">Austrian region
          <select id="region-filter"></select>
        </label>
      </div>
      <div class="filter-grid">
        <article class="filter-card">
          <h3 id="origin-title">Origin market</h3>
          <div class="filter-number" id="origin-advantage">0.0m</div>
          <div class="filter-sub" id="origin-copy"></div>
        </article>
        <article class="filter-card mini-bars">
          <div class="mini-row"><span>Summer</span><div class="mini-track"><div class="mini-fill summer" id="origin-summer-bar"></div></div><span id="origin-summer-value"></span></div>
          <div class="mini-row"><span>Winter</span><div class="mini-track"><div class="mini-fill winter" id="origin-winter-bar"></div></div><span id="origin-winter-value"></span></div>
        </article>
        <article class="filter-card">
          <h3 id="region-title">Region</h3>
          <div class="filter-number" id="region-advantage">0.0m</div>
          <div class="filter-sub" id="region-copy"></div>
        </article>
        <article class="filter-card mini-bars">
          <div class="mini-row"><span>Summer</span><div class="mini-track"><div class="mini-fill summer" id="region-summer-bar"></div></div><span id="region-summer-value"></span></div>
          <div class="mini-row"><span>Winter</span><div class="mini-track"><div class="mini-fill winter" id="region-winter-bar"></div></div><span id="region-winter-value"></span></div>
        </article>
      </div>
    </section>

    <section class="insights">
      <article class="insight"><h2>International demand is summer-led</h2><p>{html.escape(context["insight_origin"])}</p></article>
      <article class="insight"><h2>Regions broaden the value</h2><p>{html.escape(context["insight_region"])}</p></article>
      <article class="insight"><h2>Message for promotion</h2><p>{html.escape(context["insight_message"])}</p></article>
    </section>
    <footer>Source: data.europa.eu / Statistics Austria accommodation statistics. Data preparation: semicolon-separated fact and lookup CSVs combined into one analysis table.</footer>
  </div>
  <script id="interactive-data" type="application/json">{interactive_json}</script>
  <script>
    const data = JSON.parse(document.getElementById("interactive-data").textContent);
    const fmtM = (value) => `${{(value / 1000000).toFixed(1)}}m`;
    const pct = (part, whole) => whole === 0 ? "0.0%" : `${{(part / whole * 100).toFixed(1)}}%`;

    function fillSelect(id, rows, labelKey) {{
      const select = document.getElementById(id);
      select.innerHTML = "";
      rows.forEach((row, index) => {{
        const option = document.createElement("option");
        option.value = index;
        option.textContent = row[labelKey];
        select.appendChild(option);
      }});
    }}

    function updatePair(prefix, row, label) {{
      const max = Math.max(row.summer, row.winter, 1);
      const advantage = row.summer - row.winter;
      const direction = advantage >= 0 ? "summer advantage" : "winter advantage";
      document.getElementById(`${{prefix}}-title`).textContent = label;
      document.getElementById(`${{prefix}}-advantage`).textContent = fmtM(Math.abs(advantage));
      document.getElementById(`${{prefix}}-copy`).textContent =
        `${{direction}}: ${{pct(Math.abs(advantage), advantage >= 0 ? row.winter : row.summer)}}. Summer: ${{fmtM(row.summer)}}. Winter: ${{fmtM(row.winter)}}.`;
      document.getElementById(`${{prefix}}-summer-value`).textContent = fmtM(row.summer);
      document.getElementById(`${{prefix}}-winter-value`).textContent = fmtM(row.winter);
      document.getElementById(`${{prefix}}-summer-bar`).style.width = `${{row.summer / max * 100}}%`;
      document.getElementById(`${{prefix}}-winter-bar`).style.width = `${{row.winter / max * 100}}%`;
    }}

    function updateExplorer() {{
      const origin = data.origins[Number(document.getElementById("origin-filter").value)];
      const region = data.regions[Number(document.getElementById("region-filter").value)];
      updatePair("origin", origin, origin.name);
      updatePair("region", region, region.name);
    }}

    fillSelect("origin-filter", data.origins, "name");
    fillSelect("region-filter", data.regions, "name");
    document.getElementById("origin-filter").addEventListener("change", updateExplorer);
    document.getElementById("region-filter").addEventListener("change", updateExplorer);
    updateExplorer();
  </script>
</body>
</html>"""


def make_report_html(context):
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Austria Tourism Analysis Report</title>
  <style>
    body {{
      margin: 0;
      color: #172033;
      background: #f5f7fa;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.5;
    }}
    .report {{
      width: min(980px, calc(100% - 32px));
      margin: 24px auto;
      background: #fff;
      border: 1px solid #d9e1ea;
      border-radius: 8px;
      padding: 34px;
    }}
    h1 {{ margin: 0 0 8px; font-size: 34px; line-height: 1.08; }}
    h2 {{ margin-top: 30px; font-size: 20px; }}
    p {{ color: #455064; }}
    .summary {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin: 22px 0;
    }}
    .metric {{
      border: 1px solid #d9e1ea;
      border-radius: 8px;
      padding: 14px;
      min-height: 98px;
    }}
    .label {{ color: #637083; font-weight: 700; font-size: 12px; }}
    .value {{ font-size: 27px; font-weight: 850; margin-top: 8px; }}
    ul {{ padding-left: 21px; }}
    li {{ margin: 7px 0; color: #455064; }}
    figure {{ margin: 18px 0 26px; border: 1px solid #d9e1ea; border-radius: 8px; overflow: hidden; }}
    figure img {{ display: block; width: 100%; height: auto; background: #fff; }}
    figcaption {{ padding: 9px 12px; color: #637083; font-size: 13px; border-top: 1px solid #d9e1ea; }}
    @media print {{
      body {{ background: #fff; }}
      .report {{ width: 100%; margin: 0; border: 0; padding: 18px; }}
      figure {{ break-inside: avoid; }}
    }}
    @media (max-width: 760px) {{ .summary {{ grid-template-columns: 1fr 1fr; }} }}
  </style>
</head>
<body>
  <article class="report">
    <h1>Austria tourism dashboard analysis</h1>
    <p>Position: promote summer tourism for the Austrian National Tourist Office.</p>

    <section class="summary">
      <div class="metric"><div class="label">Summer overnight stays</div><div class="value">{context["summer_total_m"]}</div></div>
      <div class="metric"><div class="label">Winter overnight stays</div><div class="value">{context["winter_total_m"]}</div></div>
      <div class="metric"><div class="label">Summer advantage</div><div class="value">{context["advantage_m"]}</div></div>
      <div class="metric"><div class="label">Lead region</div><div class="value">{html.escape(context["lead_region"])}</div></div>
    </section>

    <h2>Data preparation</h2>
    <p>The semicolon-separated source files were combined into one analysis table. The main fact table was joined to the month, country-of-origin, and Austrian federal-state lookup tables. Austrian and German origin subregions were consolidated to country-level origin markets to make the dashboard easier to read.</p>
    <p>Winter is defined as November to April; summer is defined as May to October. Because the source ends in March 2025, the latest complete comparable seasons are {html.escape(context["winter_label"])} and {html.escape(context["summer_label"])}.</p>

    <h2>Main result</h2>
    <p>Summer tourism is stronger in the latest complete comparison. {html.escape(context["summer_label"])} reached {context["summer_total_m"]} overnight stays, compared with {context["winter_total_m"]} in {html.escape(context["winter_label"])}. This is a summer advantage of {context["advantage_m"]}, or {context["advantage_pct"]} versus winter.</p>

    <h2>Highlights</h2>
    <ul>
      <li>Germany is the most important summer origin market, followed by Austria and the Netherlands.</li>
      <li>Tyrol is the most important Austrian region in absolute summer volume, with {context["lead_region_share"]} of national summer overnight stays.</li>
      <li>Summer performs especially well as a broad national product: Alpine regions stay important while Vienna, Carinthia, Styria, Upper Austria, Lower Austria, and Burgenland all show a summer-over-winter advantage.</li>
    </ul>

    <h2>Dashboard visuals</h2>
    <figure><img src="screenshots/season-compare.png" alt="Season head-to-head chart"><figcaption>Visual 1: bar chart comparing total summer and winter overnight stays.</figcaption></figure>
    <figure><img src="screenshots/origins.png" alt="Top summer origin markets chart"><figcaption>Visual 2: horizontal bar chart highlighting countries of origin.</figcaption></figure>
    <figure><img src="screenshots/regions.png" alt="Regional season profile chart"><figcaption>Visual 3: paired bar chart highlighting the most important Austrian federal states.</figcaption></figure>
    <figure><img src="screenshots/trend.png" alt="Seasonal trend line chart"><figcaption>Visual 4: line chart showing the seasonal trend over ten complete seasons.</figcaption></figure>
  </article>
</body>
</html>"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    WIDGET_DIR.mkdir(parents=True, exist_ok=True)

    months = read_lookup(MONTH_FILE)
    origins = read_lookup(ORIGIN_FILE)
    regions = read_lookup(REGION_FILE)

    combined_path = OUT_DIR / "combined_overnights_austria.csv"
    season_months = defaultdict(set)
    season_totals = defaultdict(int)
    region_totals = defaultdict(int)
    origin_totals = defaultdict(int)
    trend_totals = defaultdict(int)

    with FACT_FILE.open(encoding="utf-8-sig", newline="") as source, combined_path.open("w", encoding="utf-8", newline="") as target:
        reader = csv.DictReader(source, delimiter=";")
        fieldnames = [
            "month_code",
            "year",
            "month",
            "season",
            "season_year",
            "season_label",
            "region_code",
            "region",
            "origin_code",
            "origin_name",
            "origin_group",
            "arrivals",
            "overnight_stays",
        ]
        writer = csv.DictWriter(target, fieldnames=fieldnames)
        writer.writeheader()
        for row in reader:
            month_code = row["C-SDB_TIT-0"]
            year = int(month_code[:4])
            month = int(month_code[4:6])
            season, sy = season_for(month, year)
            label = season_label(season, sy)
            region = regions.get(row["C-W96-0"], row["C-W96-0"])
            origin_name = origins.get(row["C-C93-2"], row["C-C93-2"])
            group = origin_group(row["C-C93-2"], origin_name)
            arrivals = int(row["F-ANK"] or 0)
            overnights = int(row["F-UEB"] or 0)
            writer.writerow(
                {
                    "month_code": month_code,
                    "year": year,
                    "month": month,
                    "season": season,
                    "season_year": sy,
                    "season_label": label,
                    "region_code": row["C-W96-0"],
                    "region": region,
                    "origin_code": row["C-C93-2"],
                    "origin_name": origin_name,
                    "origin_group": group,
                    "arrivals": arrivals,
                    "overnight_stays": overnights,
                }
            )
            season_months[(season, sy)].add(month)
            season_totals[(season, sy)] += overnights
            region_totals[(season, sy, region)] += overnights
            origin_totals[(season, sy, group)] += overnights
            trend_totals[(season, sy)] += overnights

    complete_winter = sorted(sy for season, sy in season_months if season == "Winter" and season_months[(season, sy)] == WINTER_MONTHS)
    complete_summer = sorted(sy for season, sy in season_months if season == "Summer" and season_months[(season, sy)] == SUMMER_MONTHS)
    latest_common = min(max(complete_winter), max(complete_summer))
    winter_key = ("Winter", latest_common)
    summer_key = ("Summer", latest_common)
    winter_total = season_totals[winter_key]
    summer_total = season_totals[summer_key]
    advantage = summer_total - winter_total
    advantage_percent = pct(advantage, winter_total)

    origin_rows = []
    for (season, sy, group), value in origin_totals.items():
        if (season, sy) == summer_key:
            origin_rows.append(
                {
                    "name": group,
                    "value": value,
                    "label": f"{fmt_m(value)}",
                    "winter": origin_totals.get(("Winter", latest_common, group), 0),
                }
            )
    origin_rows.sort(key=lambda item: item["value"], reverse=True)
    top_origins = origin_rows[:9]

    region_rows = []
    for region in sorted({key[2] for key in region_totals if key[0] in {"Winter", "Summer"}}):
        winter = region_totals.get(("Winter", latest_common, region), 0)
        summer = region_totals.get(("Summer", latest_common, region), 0)
        region_rows.append(
            {
                "region": region,
                "winter": winter,
                "summer": summer,
                "advantage": summer - winter,
                "advantage_pct": pct(summer - winter, winter),
            }
        )
    region_rows.sort(key=lambda item: item["summer"], reverse=True)

    trend_rows = []
    start_year = latest_common - 9
    for year in range(start_year, latest_common + 1):
        if ("Winter", year) in season_totals and ("Summer", year) in season_totals:
            trend_rows.append(
                {
                    "year": year,
                    "winter": trend_totals[("Winter", year)],
                    "summer": trend_totals[("Summer", year)],
                }
            )

    season_compare_rows = [
        {"name": season_label(*summer_key), "value": summer_total, "label": fmt_m(summer_total)},
        {"name": season_label(*winter_key), "value": winter_total, "label": fmt_m(winter_total)},
    ]
    widgets = {
        "season_compare": bar_chart(
            "Season head-to-head",
            "National overnight stays, latest complete comparable seasons",
            season_compare_rows,
            color="#2e7d57",
            compare_color="#315f8f",
        ),
        "origins": bar_chart(
            "Top origin markets in summer",
            "Grouped by country/market of origin; Austrian and German regions are consolidated",
            top_origins,
            color="#2e7d57",
            compare_color="#c38a22",
        ),
        "regions": paired_region_chart(region_rows, season_label(*winter_key), season_label(*summer_key)),
        "trend": line_chart("Seasonal trend", "Ten-year view of complete winter and summer seasons", trend_rows),
    }

    for name, svg in widgets.items():
        (WIDGET_DIR / f"{safe_id(name)}.svg").write_text(svg, encoding="utf-8")

    lead_region = region_rows[0]
    second_origin = top_origins[1] if len(top_origins) > 1 else top_origins[0]
    interactive_origins = [
        {
            "name": row["name"],
            "summer": row["value"],
            "winter": row["winter"],
        }
        for row in origin_rows[:30]
    ]
    interactive_regions = [
        {
            "name": row["region"],
            "summer": row["summer"],
            "winter": row["winter"],
        }
        for row in region_rows
    ]
    context = {
        "winter_label": season_label(*winter_key),
        "summer_label": season_label(*summer_key),
        "winter_total_m": fmt_m(winter_total),
        "summer_total_m": fmt_m(summer_total),
        "advantage_m": fmt_m(advantage),
        "advantage_pct": fmt_pct(advantage_percent),
        "lead_region": lead_region["region"],
        "lead_region_share": f"{pct(lead_region['summer'], summer_total):.1f}%",
        "hero_message": (
            f"In the latest complete comparison, {season_label(*summer_key)} generated {fmt_m(summer_total)} overnight stays, "
            f"{fmt_m(advantage)} more than {season_label(*winter_key)}. The result shows that Austria's warm-season appeal reaches both cities and Alpine regions."
        ),
        "method_note": (
            f"The dashboard uses the latest complete comparable periods because the source ends in March 2025. "
            f"Winter means November-April; summer means May-October."
        ),
        "insight_origin": (
            f"{top_origins[0]['name']} is the largest summer origin market with {fmt_m(top_origins[0]['value'])} overnight stays. "
            f"{second_origin['name']} follows with {fmt_m(second_origin['value'])}, showing that nearby markets remain central while summer adds broad appeal."
        ),
        "insight_region": (
            f"{lead_region['region']} leads summer demand with {fmt_m(lead_region['summer'])} overnight stays, "
            f"while several regions outperform their winter volumes."
        ),
        "insight_message": (
            f"Summer should be positioned as Austria's strongest overnight-stay season: higher national volume, wider regional distribution, "
            f"and reliable demand from nearby markets."
        ),
        "interactive": {
            "origins": interactive_origins,
            "regions": interactive_regions,
        },
    }

    dashboard_path = OUT_DIR / "dashboard.html"
    dashboard_path.write_text(make_dashboard_html(context, widgets), encoding="utf-8")

    report_path = OUT_DIR / "analysis_report.md"
    report_path.write_text(
        f"""# Austria Tourism Dashboard Analysis

## Data preparation

The semicolon-separated source files were combined into `combined_overnights_austria.csv`. The fact table was joined to the month, origin, and Austrian-region lookup tables. Austrian and German origin subregions were consolidated into country-level origin markets for clearer dashboard storytelling.

Winter is defined as November to April. Summer is defined as May to October. Since the source ends in March 2025, the latest complete comparable periods are **{season_label(*winter_key)}** and **{season_label(*summer_key)}**.

## Main message

Summer tourism performs better than winter tourism in the latest complete comparison. {season_label(*summer_key)} reached **{fmt_m(summer_total)} overnight stays**, compared with **{fmt_m(winter_total)}** in {season_label(*winter_key)}. That is a summer advantage of **{fmt_m(advantage)}** overnight stays, or **{fmt_pct(advantage_percent)}** versus winter.

## Highlights

- **Top origin market:** {top_origins[0]['name']} with {fmt_m(top_origins[0]['value'])} summer overnight stays.
- **Most important region:** {lead_region['region']} with {fmt_m(lead_region['summer'])} summer overnight stays, equal to {pct(lead_region['summer'], summer_total):.1f}% of the national summer total.
- **Best story angle:** Austria's summer offer combines high-volume Alpine regions, cities, lakes, and strong nearby origin markets, making summer the stronger season for overnight-stay promotion.

## Dashboard widgets / screenshots

![Season head-to-head](screenshots/season-compare.png)

![Top summer origin markets](screenshots/origins.png)

![Regional comparison](screenshots/regions.png)

![Seasonal trend](screenshots/trend.png)

## Files

- `dashboard.html` - one-page dashboard.
- `combined_overnights_austria.csv` - combined analysis dataset.
- `screenshots/*.png` - dashboard visual screenshots for the report.
- `widgets/*.svg` - source chart widgets.
""",
        encoding="utf-8",
    )

    report_html_path = OUT_DIR / "submission_report.html"
    report_html_path.write_text(make_report_html(context), encoding="utf-8")

    summary_path = OUT_DIR / "summary_metrics.json"
    summary_path.write_text(json.dumps(context, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Wrote {combined_path}")
    print(f"Wrote {dashboard_path}")
    print(f"Wrote {report_path}")
    print(f"Wrote {report_html_path}")
    print(f"Winter total: {fmt_m(winter_total)}")
    print(f"Summer total: {fmt_m(summer_total)}")
    print(f"Summer advantage: {fmt_m(advantage)} ({fmt_pct(advantage_percent)})")


if __name__ == "__main__":
    main()
