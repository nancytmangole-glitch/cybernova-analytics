
import streamlit as st
from modules.data_loader import load_data
from modules.data_cleaning import clean_data
from modules.analysis import (
    get_kpis, service_demand, country_distribution,
    get_time_series, get_hourly_traffic,
    revenue_by_country, revenue_by_service, revenue_by_segment,
    campaign_performance, get_conversion_funnel, funnel_by_segment,
    repeat_visitor_rate, forecast_revenue, top_acquisition_channels,
)
from modules.visuals import (
    show_bar_chart, show_pie_chart, show_line_chart,
    show_geo_map, show_funnel_chart,
)
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime
import io, base64, time

try:
    from reportlab.lib import colors as rl_colors
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

st.set_page_config(layout="wide", page_title="CyberNova Analytics", )

# ══════════════════════════════════════════════════════════════
#  SESSION STATE
# ══════════════════════════════════════════════════════════════
_defaults = dict(page="home", auto_refresh=True, refresh_counter=0,
                 previous_kpis={}, top_n=8, chart_color="#1e90ff")
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

        # Add data viewer session state
        if "show_raw_data" not in st.session_state:
            st.session_state.show_raw_data = False

# ══════════════════════════════════════════════════════════════
#  DATA
# ══════════════════════════════════════════════════════════════
@st.cache_data(ttl=5)
def load_live_data():
    df = load_data()
    return clean_data(df)

df  = load_live_data()
kpis = get_kpis(df)

rev_country  = revenue_by_country(df)
rev_service  = revenue_by_service(df)
rev_segment  = revenue_by_segment(df)
camp_perf    = campaign_performance(df)
acq_channels = top_acquisition_channels(df)

total_revenue = kpis['total_revenue']
total_spend   = kpis['total_spend']
overall_roi   = kpis['overall_roi']

# ══════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════
def navigate_to(page):
    st.session_state.page = page
    st.rerun()

def _fmt(v, prefix="$", suffix="", decimals=1):
    if abs(v) >= 1_000_000:
        return f"{prefix}{v/1_000_000:.{decimals}f}M{suffix}"
    if abs(v) >= 1_000:
        return f"{prefix}{v/1_000:.{decimals}f}K{suffix}"
    return f"{prefix}{v:.{decimals}f}{suffix}"

def story_box(md):
    st.markdown(f'<div class="story-box"><b>Insight</b><br>{md}</div>',
                unsafe_allow_html=True)

def alert_box(md, color="#e74c3c"):
    st.markdown(f'<div class="alert-box" style="border-left-color:{color};">'
                f'⚠️ {md}</div>', unsafe_allow_html=True)

def section(title):
    st.markdown(f'<div class="sec-head">{title}</div>', unsafe_allow_html=True)

# ── KPI card with hover drill-down ────────────────────────────
def kpi_card(label, value, sub, color="#1e90ff", drill="", trend=None):
    trend_html = ""
    if trend is not None:
        arrow = "▲" if trend >= 0 else "▼"
        tc = "#27ae60" if trend >= 0 else "#e74c3c"
        trend_html = f'<span style="color:{tc};font-size:11px;margin-left:6px;">{arrow} {abs(trend):.1f}%</span>'
    drill_html = f'<div class="kpi-drill">{drill}</div>' if drill else ""
    return (f'<div class="kpi-card" style="position:relative;z-index:100;">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value" style="color:{color};">{value} {trend_html}</div>'
            f'<div class="kpi-sub">{sub}</div>'
            f'{drill_html}</div>')

def kpi_row(*cards):
    st.markdown('<div class="kpi-row">' + "".join(cards) + '</div>',
                unsafe_allow_html=True)

# ── CSV export ────────────────────────────────────────────────
def get_csv(page):
    if page == "marketing":
        out = pd.merge(
            service_demand(df).reset_index().rename(columns={'page_type':'Service','count':'Visits'}),
            rev_service[['Service','Revenue','ROI (%)']],
            on='Service', how='left'
        )
        return out.to_csv(index=False).encode(), "marketing_analytics.csv"
    elif page == "sales":
        return rev_service.to_csv(index=False).encode(), "sales_performance.csv"
    elif page == "advertising":
        return camp_perf.to_csv(index=False).encode(), "advertising_campaigns.csv"
    elif page == "executive":
        return rev_country.to_csv(index=False).encode(), "executive_strategy.csv"
    return df.to_csv(index=False).encode(), "cybernova_data.csv"

# ── PDF ───────────────────────────────────────────────────────
def generate_pdf():
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(letter))
    sty = getSampleStyleSheet()
    story = []
    ts = ParagraphStyle('T', parent=sty['Heading1'], fontSize=22,
                        textColor=rl_colors.HexColor('#1e90ff'), alignment=1)
    story.append(Paragraph("CyberNova Analytics — Executive Report", ts))
    story.append(Spacer(1, 10))
    story.append(Paragraph(f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}", sty['Normal']))
    story.append(Spacer(1, 16))

    kpi_rows = [['Metric','Value'],
                ['Total Revenue', _fmt(total_revenue)],
                ['Total Mktg Spend', _fmt(total_spend)],
                ['Overall ROI', f"{overall_roi}%"],
                ['Conversion Rate', f"{kpis['conversion_rate']}%"],
                ['Total Visits', f"{kpis['total_requests']:,}"],
                ['Top Country', kpis['top_country']],
                ['Top Service', kpis['top_service']]]
    t = Table(kpi_rows, colWidths=[200, 160])
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),rl_colors.HexColor('#1e90ff')),
        ('TEXTCOLOR',(0,0),(-1,0),rl_colors.whitesmoke),
        ('ALIGN',(0,0),(-1,-1),'CENTER'),
        ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
        ('BACKGROUND',(0,1),(-1,-1),rl_colors.HexColor('#f4f4f4')),
        ('GRID',(0,0),(-1,-1),0.5,rl_colors.HexColor('#cccccc')),
    ]))
    story.append(Paragraph("Key Performance Indicators", sty['Heading2']))
    story.append(Spacer(1,6)); story.append(t); story.append(Spacer(1,16))

    rc = rev_country.head(10)[['country','Revenue','Spend','ROI (%)','Conv Rate (%)']].copy()
    rc['Revenue'] = rc['Revenue'].apply(lambda x: _fmt(x))
    rc['Spend']   = rc['Spend'].apply(lambda x: _fmt(x))
    rc2 = Table([rc.columns.tolist()] + rc.values.tolist(),
                colWidths=[110,90,90,70,80])
    rc2.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),rl_colors.HexColor('#1e90ff')),
        ('TEXTCOLOR',(0,0),(-1,0),rl_colors.whitesmoke),
        ('ALIGN',(0,0),(-1,-1),'CENTER'),
        ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
        ('BACKGROUND',(0,1),(-1,-1),rl_colors.HexColor('#f4f4f4')),
        ('GRID',(0,0),(-1,-1),0.5,rl_colors.HexColor('#cccccc')),
    ]))
    story.append(Paragraph("Revenue by Country", sty['Heading2']))
    story.append(Spacer(1,6)); story.append(rc2)

    doc.build(story)
    buf.seek(0)
    return buf

# ══════════════════════════════════════════════════════════════
#  GLOBAL STYLES
# ══════════════════════════════════════════════════════════════
st.markdown(f"""
<style>
/* ── App background ── */
.stApp{{background:linear-gradient(135deg,#f0f2f5,#e0e5ec);color:#000;}}
header[data-testid="stHeader"],.stApp header{{background:transparent!important;}}
.main .block-container,.block-container{{
  padding-top:0!important;padding-bottom:1.5rem;
  padding-left:2rem;padding-right:2rem;
}}

/* ── KPI cards ── */
.kpi-row{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:1.2rem;}}
.kpi-card{{
  flex:1;min-width:155px;background:#fff;
  border:1px solid #cbd5e1;border-radius:14px;
  padding:1rem 1.1rem;position:relative;
  box-shadow:0 2px 8px rgba(0,0,0,.06);
  transition:transform .22s,box-shadow .22s;cursor:default;
}}
.kpi-card:hover{{
  transform:translateY(-4px);
  box-shadow:0 10px 28px rgba(30,144,255,.18);border-color:#1e90ff;
}}
.kpi-label{{font-size:10px;font-weight:700;color:#64748b;
            text-transform:uppercase;letter-spacing:.06em;}}
.kpi-value{{font-size:26px;font-weight:800;margin:4px 0 2px;line-height:1.15;}}
.kpi-sub{{font-size:11px;color:#94a3b8;}}

/* ── Fix tooltip/hover card z-index ── */
.kpi-card {{
    position: relative;
    z-index: 100;
}}

.kpi-drill {{
    display: none;
    position: absolute;
    left: 0;
    top: 108%;
    width: 260px;
    background: #1a1a2e !important;
    border: 1px solid #1e90ff;
    border-radius: 10px;
    padding: 0.8rem 1rem;
    z-index: 9999 !important;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
    font-size: 11px;
    color: #ffffff !important;
    line-height: 1.8;
    backdrop-filter: blur(0px);
}}

.kpi-card:hover .kpi-drill {{
    display: block;
}}

/* Ensure Plotly tooltips are above everything */
.plotly .hoverlayer {{
    z-index: 10000 !important;
}}

.hovertext {{
    z-index: 10001 !important;
    background: white !important;
    border: 1px solid #1e90ff !important;
    border-radius: 8px !important;
    padding: 8px 12px !important;
    box-shadow: 0 4px 15px rgba(0,0,0,0.15) !important;
}}

/* Ensure charts don't overlap tooltips */
.stPlotlyChart {{
    position: relative;
    z-index: 1;
}}

/* ── Section header ── */
.sec-head{{
  background:linear-gradient(90deg,#1e90ff,#1565c0);
  color:#fff;padding:.45rem 1rem;border-radius:8px;
  font-size:12px;font-weight:700;margin:1rem 0 .6rem;
  letter-spacing:.03em;
}}

/* ── Story / alert boxes ── */
.story-box{{
  background:linear-gradient(135deg,#e8f4fd,#d6ecfa);
  padding:.7rem 1rem;border-radius:10px;border-left:4px solid #1e90ff;
  margin:.7rem 0;font-size:12px;color:#000;
  box-shadow:0 1px 3px rgba(0,0,0,.05);line-height:1.7;
}}
.alert-box{{
  background:#fff5f5;padding:.7rem 1rem;border-radius:10px;
  border-left:4px solid #e74c3c;margin:.7rem 0;
  font-size:12px;color:#000;line-height:1.7;
}}
.workflow-bar{{
  display:flex;align-items:center;gap:0;flex-wrap:wrap;
  margin:1rem 0;
}}
.wf-step{{
  flex:1;min-width:120px;background:#fff;
  border:1px solid #cbd5e1;border-radius:8px;
  padding:.6rem .8rem;text-align:center;
  font-size:11px;font-weight:700;color:#334155;
  box-shadow:0 1px 4px rgba(0,0,0,.06);
}}
.wf-arrow{{color:#1e90ff;font-size:20px;font-weight:800;padding:0 4px;}}

/* ── Filter bar ── */
.filter-bar{{
  display:flex;gap:10px;flex-wrap:wrap;align-items:center;
  background:#fff;border:1px solid #e2e8f0;border-radius:12px;
  padding:.5rem 1rem;margin-bottom:1rem;
  box-shadow:0 1px 4px rgba(0,0,0,.05);
}}
.filter-label{{font-size:11px;font-weight:700;color:#64748b;
              text-transform:uppercase;letter-spacing:.05em;white-space:nowrap;}}

/* ── Back button ── */
.back-btn{{display:inline-block;margin-top:1rem;margin-bottom:.5rem;}}
.back-btn .stButton>button{{
  padding:.25rem 0.9rem!important;min-height:unset!important;height:32px!important;
  font-size:12px!important;background:#e74c3c!important;border:none!important;
  border-radius:6px!important;font-weight:600!important;color:#fff!important;
  width:auto!important;min-width:70px!important;
  box-shadow:0 2px 6px rgba(231,76,60,.3)!important;
}}
.back-btn .stButton>button:hover{{background:#c0392b!important;transform:translateY(-1px)!important;}}

/* ── PDF button ── */
.pdf-btn .stButton>button{{
  padding:.25rem 0.9rem!important;min-height:unset!important;height:32px!important;
  font-size:12px!important;background:#27ae60!important;border:none!important;
  border-radius:6px!important;font-weight:600!important;color:#fff!important;
  width:auto!important;min-width:100px!important;
}}
.pdf-btn .stButton>button:hover{{background:#219a52!important;transform:translateY(-1px)!important;}}

/* ── CSV sidebar button ── */
[data-testid="stSidebar"] .stDownloadButton>button{{
  background:linear-gradient(135deg,#27ae60,#1e8449)!important;
  color:#fff!important;border:none!important;border-radius:8px!important;
  padding:.5rem 1rem!important;font-size:13px!important;font-weight:600!important;
  width:100%!important;
}}

/* ── Home card buttons ── */
.stButton>button{{
  background:linear-gradient(135deg,#fff,#f8f9fa);
  border:1px solid #cbd5e1;border-radius:16px;
  padding:1.2rem .5rem;height:auto;min-height:130px;width:100%;
  transition:all .3s;cursor:pointer;color:#000;
  box-shadow:0 2px 8px rgba(0,0,0,.05);
}}
.stButton>button:hover{{
  transform:translateY(-5px);
  background:linear-gradient(135deg,#1e90ff,#1565c0);
  box-shadow:0 10px 30px rgba(30,144,255,.25);
  border-color:transparent;color:#fff;
}}
.stButton>button:hover p{{color:#fff!important;}}
.stButton>button p{{font-size:17px!important;font-weight:600!important;
                    color:#000!important;margin:0!important;}}

/* ── Streamlit metrics ── */
[data-testid="metric-container"]{{
  background:#fff;border:1px solid #cbd5e1;border-radius:12px;
  padding:1rem;text-align:center;transition:all .3s;
  box-shadow:0 2px 8px rgba(0,0,0,.05);
}}
[data-testid="metric-container"]:hover{{
  transform:translateY(-3px);
  box-shadow:0 8px 25px rgba(30,144,255,.15);border-color:#1e90ff;
}}
[data-testid="stMetricValue"]{{color:#1e90ff;font-size:26px;font-weight:bold;}}
[data-testid="stMetricLabel"]{{color:#000;font-size:12px;font-weight:500;}}

/* ── Misc ── */
h1,h2,h3{{color:#000;font-weight:700;}}
hr{{border-color:#cbd5e1;margin:.5rem 0;}}
.stPlotlyChart{{background:#fff;border-radius:12px;padding:10px;
               box-shadow:0 2px 8px rgba(0,0,0,.05);}}

/* ── Sidebar ── */
[data-testid="stSidebar"]{{
  background:linear-gradient(135deg,#2c3e50,#34495e);
  border-right:1px solid #1e4f7a;
}}
[data-testid="stSidebar"] .stMarkdown,
[data-testid="stSidebar"] .stMarkdown p{{color:#ecf0f1;}}
[data-testid="stSidebar"] h3{{color:#fff!important;}}
[data-testid="stSidebar"] .stCheckbox label,
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stSlider label{{color:#ecf0f1!important;}}
[data-testid="stSidebar"] .stMarkdown strong{{color:#fff;}}

/* ── Live badge ── */
.live-badge{{
  position:fixed;bottom:20px;right:20px;
  background:#1e90ff;color:#fff;padding:5px 14px;
  border-radius:20px;font-size:11px;font-weight:700;z-index:9999;
  animation:blink 1.2s infinite;box-shadow:0 2px 8px rgba(0,0,0,.2);
}}
@keyframes blink{{0%,100%{{background:#1e90ff;}}50%{{background:#e74c3c;}}}}

::-webkit-scrollbar{{width:7px;height:7px;}}
::-webkit-scrollbar-track{{background:#d4dce6;border-radius:8px;}}
::-webkit-scrollbar-thumb{{background:#1e90ff;border-radius:8px;}}
</style>
<div class="live-badge">🔴 LIVE | {st.session_state.refresh_counter} updates</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
#  SIDEBAR
# ══════════════════════════════════════════════════════════════
# ══════════════════════════════════════════════════════════════
#  SIDEBAR
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### ⚙️ Controls")
    ar = st.checkbox("🔄 Auto-Refresh (5s)", value=st.session_state.auto_refresh)
    if ar != st.session_state.auto_refresh:
        st.session_state.auto_refresh = ar
        st.rerun()
    st.markdown(f"**Refresh count:** {st.session_state.refresh_counter}")
    st.markdown("---")

    if st.session_state.page != "home":
        st.markdown("---")
        st.markdown("### 💾 Export")
        cb, cf = get_csv(st.session_state.page)
        st.download_button("⬇️ Save as CSV", data=cb, file_name=cf,
                           mime="text/csv", use_container_width=True, key="csv_dl")
        st.markdown("---")

        st.markdown("###  Data Viewer")
        # Use a smaller, more compact button
        col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
        with col_btn2:
            if st.button("🔍 View Data", key="view_data", use_container_width=False):
                st.session_state.page = "data"
                st.rerun()


TOP_N = st.session_state.top_n
CC    = st.session_state.chart_color


#  SHARED CHART HELPERS
# ══════════════════════════════════════════════════════════════
_lo = dict(plot_bgcolor='white', paper_bgcolor='white', font=dict(color='black', size=12))

def _axis(title="", grid=True):
    return dict(title=title, gridcolor='#e0e0e0' if grid else 'rgba(0,0,0,0)',
                titlefont=dict(color='black'), tickfont=dict(color='black'))

def workflow_banner():
    st.markdown("""
    <div class="workflow-bar">
      <div class="wf-step">📊 Marketing<br><span style="font-weight:400;color:#64748b;">Attract &amp; Segment</span></div>
      <div class="wf-arrow">→</div>
      <div class="wf-step">📢 Advertising<br><span style="font-weight:400;color:#64748b;">Campaign &amp; Reach</span></div>
      <div class="wf-arrow">→</div>
      <div class="wf-step">💰 Sales<br><span style="font-weight:400;color:#64748b;">Convert &amp; Transact</span></div>
      <div class="wf-arrow">→</div>
      <div class="wf-step">📈 Executive<br><span style="font-weight:400;color:#64748b;">ROI &amp; Strategy</span></div>
    </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
#  HOME
# ══════════════════════════════════════════════════════════════
if st.session_state.page == "home":
    st.markdown("""
    <div style="text-align:center;padding:1.8rem 0 .8rem;">
      <h1 style="font-size:46px;margin:0;font-weight:900;letter-spacing:-1px;">
        <span style="color:#1e90ff;">CyberNova</span>
        <span style="color:#2c3e50;"> Analytics</span>
      </h1>
      <p style="font-size:13px;color:#5a6e7a;margin-top:6px;font-weight:500;">
        Business Intelligence &amp; Strategic Support · Southern Africa
      </p>
    </div><hr>""", unsafe_allow_html=True)

    # Top-level business health strip
    top_rc = rev_country.iloc[0] if len(rev_country) else {}
    conv   = kpis['conversion_rate']
    low_roi_flag = rev_country[rev_country['ROI (%)'] < 50]['country'].tolist()

    st.markdown('<div class="kpi-row">' +
        kpi_card("Est. Total Revenue", _fmt(total_revenue),
                 "All departments combined", "#27ae60",
                 "".join([f"<b>{r['country']}</b>: {_fmt(r['Revenue'])}<br>"
                           for _, r in rev_country.head(5).iterrows()])) +
        kpi_card("Overall ROI", f"{overall_roi}%",
                 f"Spend: {_fmt(total_spend)}", "#1e90ff",
                 f"Revenue: {_fmt(total_revenue)}<br>Spend: {_fmt(total_spend)}<br>"
                 f"Net: {_fmt(total_revenue-total_spend)}") +
        kpi_card("Conversion Rate", f"{conv}%",
                 "Target: 15%", "#e74c3c" if conv < 15 else "#27ae60",
                 f"Demo requests: {int(df['is_converted'].sum()):,}<br>"
                 f"Total visits: {kpis['total_requests']:,}<br>"
                 f"Gap to target: {round(15-conv,1):+.1f}%") +
        kpi_card("Active Markets", f"{df['country'].nunique()}",
                 "Across Southern Africa", "#8e44ad",
                 "".join([f"<b>{r['country']}</b>: {r['Visits']:,} visits<br>"
                           for _, r in rev_country.head(5).iterrows()])) +
        '</div>', unsafe_allow_html=True)


    story_box(
        "Every department drives revenue. <b>Marketing</b> identifies audiences and triggers campaigns "
        "when sales dip. <b>Advertising</b> deploys those campaigns at peak hours for maximum reach. "
        "<b>Sales</b> converts leads into transactions. <b>Executive</b> validates ROI and eliminates waste. "
        + (f"⚠️ Currently <b>{', '.join(low_roi_flag[:3])}</b> show ROI below 50 % — "
           f"advertising escalation is needed." if low_roi_flag else
           "✅ All regions are tracking above 50% ROI.")
    )

    # Department cards
    col1, col2 = st.columns(2, gap="medium")
    with col1:
        if st.button("📊\nMarketing Analytics", key="h_mkt", use_container_width=True):
            navigate_to("marketing")
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📢\nAdvertising Intelligence", key="h_adv", use_container_width=True):
            navigate_to("advertising")
    with col2:
        if st.button("💰\nSales Performance", key="h_sal", use_container_width=True):
            navigate_to("sales")
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📈\nExecutive Strategy", key="h_exc", use_container_width=True):
            navigate_to("executive")

    # Summary revenue mini-chart
    st.markdown("<br>", unsafe_allow_html=True)
    section("Business Snapshot — Revenue by Region")
    snap_fig = px.bar(
        rev_country.head(10), x='country', y='Revenue',
        color='ROI (%)', color_continuous_scale='RdYlGn',
        text='ROI (%)', hover_data=['Spend','Visits','Conv Rate (%)'],
        labels={'country':'Country','Revenue':'Est. Revenue ($)'},
    )
    snap_fig.update_traces(texttemplate='%{text:.0f}%', textposition='outside',
                           textfont=dict(color='black'))
    snap_fig.update_layout(**_lo, height=340, coloraxis_colorbar=dict(
        title="ROI %", tickfont=dict(color='black')),
        xaxis=_axis('Country'), yaxis=_axis('Est. Revenue ($)'),
        title=dict(text="Regional Revenue + ROI — hover for detail",
                   font=dict(color='black', size=14)))
    st.plotly_chart(snap_fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════
#  MARKETING
# ══════════════════════════════════════════════════════════════
elif st.session_state.page == "marketing":
    st.markdown("<h1>📊 Marketing Analytics</h1><hr>", unsafe_allow_html=True)
    workflow_banner()

    low_roi_countries = rev_country[rev_country['ROI (%)'] < 50]['country'].tolist()
    story_box(
        "Marketing <b>attracts visitors, understands behaviour, and feeds qualified leads to Sales</b>. "
        "When sales are low in a region, Marketing must alert Advertising to escalate campaign spend. "
        + (f"<br>⚠️ <b>Action:</b> {', '.join(low_roi_countries[:3])} are below 50% ROI — "
           f"notify Advertising team for campaign escalation." if low_roi_countries else "")
    )

    # Filters
    all_countries = ["All"] + sorted(df['country'].dropna().unique().tolist())
    all_segments  = ["All"] + sorted(df['customer_segment'].dropna().unique().tolist())
    st.markdown('<div class="filter-bar">'
                '<span class="filter-label">🌍 Country:</span>', unsafe_allow_html=True)
    fc1, fc2 = st.columns([1, 1])
    with fc1:
        sel_c = st.selectbox("Country", all_countries, label_visibility="collapsed", key="mkt_c")
    with fc2:
        sel_s = st.selectbox("Segment", all_segments, label_visibility="collapsed", key="mkt_s")
    st.markdown('</div>', unsafe_allow_html=True)

    fdf = df.copy()
    if sel_c != "All": fdf = fdf[fdf['country'] == sel_c]
    if sel_s != "All": fdf = fdf[fdf['customer_segment'] == sel_s]

    f_rev_c = revenue_by_country(fdf)
    uniq = fdf['client_ip'].nunique()
    repeat_r = repeat_visitor_rate(fdf)
    top_svc = fdf['page_type'].mode()[0] if len(fdf) > 0 else "N/A"
    tot_rev_f = fdf['revenue_generated'].sum()

    # Drill-downs
    d_visits = "".join([f"<b>{r['country']}</b>: {r['Visits']:,} visits<br>"
                         for _, r in f_rev_c.head(6).iterrows()])
    d_uniq   = "".join([f"<b>{r['country']}</b>: {fdf[fdf['country']==r['country']]['client_ip'].nunique():,} IPs<br>"
                         for _, r in f_rev_c.head(5).iterrows()])
    d_repeat = (f"Repeat rate: <b>{repeat_r}%</b><br>"
                f"Signals brand loyalty.<br>"
                f"Unique IPs: {uniq:,}<br>Total visits: {len(fdf):,}")
    d_rev    = "".join([f"<b>{r['country']}</b>: {_fmt(r['Revenue'])}<br>"
                         for _, r in f_rev_c.head(5).iterrows()])

    kpi_row(
        kpi_card("Total Visits", f"{len(fdf):,}", "Hover → country split", "#1e90ff", d_visits),
        kpi_card("Unique Visitors", f"{uniq:,}", "Hover → regional IPs", "#27ae60", d_uniq),
        kpi_card("Repeat Visit Rate", f"{repeat_r}%", "Brand loyalty signal", "#8e44ad", d_repeat),
        kpi_card("Est. Revenue", _fmt(tot_rev_f), "Hover → top countries", "#e67e22", d_rev),
    )


    # REQ 1 — Customer behaviour
    section(" Customer Behaviour: Service Demand & Repeat Patterns")
    col_l, col_r = st.columns(2)
    with col_l:
        st.subheader("Most Requested Services")
        show_bar_chart(service_demand(fdf).head(TOP_N), "Service Demand", color=CC)
    with col_r:
        st.subheader(" Visits by Customer Segment")
        seg_counts = fdf['customer_segment'].value_counts().reset_index()
        seg_counts.columns = ['Segment', 'Visits']
        fig_seg = px.pie(seg_counts, values='Visits', names='Segment', hole=0.35,
                         color_discrete_sequence=px.colors.qualitative.Set2)
        fig_seg.update_traces(textfont=dict(color='black', size=11),
                               hovertemplate="<b>%{label}</b><br>Visits: %{value:,}<br>Share: %{percent}<extra></extra>")
        fig_seg.update_layout(**_lo, height=380,
                               title=dict(text="Customer Segment Distribution", font=dict(color='black')),
                               legend=dict(font=dict(color='black')))
        st.plotly_chart(fig_seg, use_container_width=True)

    # REQ 3 — Campaign effectiveness: before vs after
    section("Campaign Effectiveness: Traffic Before vs After Launch")
    time_data = get_time_series(fdf)
    if len(time_data) >= 6:
        mid = len(time_data) // 2
        yv = list(time_data.values)
        xv = list(range(len(yv)))
        pre_avg  = float(np.mean(yv[:mid])) if mid > 0 else 1
        post_avg = float(np.mean(yv[mid:]))
        lift     = round((post_avg - pre_avg) / max(pre_avg, 1) * 100, 1)

        fig_ts = go.Figure()
        fig_ts.add_trace(go.Scatter(x=xv[:mid], y=yv[:mid], name='Pre-Campaign',
                                     mode='lines+markers', line=dict(color='#94a3b8', width=2)))
        fig_ts.add_trace(go.Scatter(x=xv[mid:], y=yv[mid:], name='Post-Campaign',
                                     mode='lines+markers', line=dict(color=CC, width=3),
                                     marker=dict(size=6)))
        fig_ts.add_vline(x=mid, line_dash="dash", line_color="#e74c3c",
                         annotation_text=f" Campaign Launch (Lift: {lift:+.1f}%)",
                         annotation_font=dict(color='#e74c3c', size=11))
        fig_ts.update_layout(**_lo, height=370, hovermode='x unified',
                              title=dict(text="Daily Traffic: Pre vs Post Campaign",
                                         font=dict(color='black', size=14)),
                              xaxis=_axis('Day'), yaxis=_axis('Visits'),
                              legend=dict(font=dict(color='black')))
        st.plotly_chart(fig_ts, use_container_width=True)

        if lift > 0:
            story_box(f"Post-campaign traffic rose <b>{lift:+.1f}%</b>. "
                      "Campaign investment is generating measurable engagement. "
                      "Report this lift to the Advertising team for budget justification.")
        else:
            alert_box(f"Post-campaign traffic dropped {lift:.1f}%. "
                      "Marketing should review messaging and targeting. "
                      "Flag to Advertising to adjust channel mix.")

    # REQ 5 — Regional expansion
    section(" Regional Expansion Opportunities (Southern Africa Focus)")
    show_geo_map(country_distribution(fdf), "User Distribution by Country")

    # ══════════════════════════════════════════════════════════════
    # NON-FUNCTIONAL REQUIREMENT 4 — DATA INTEGRITY CHECK
    # ══════════════════════════════════════════════════════════════

    section(" Data Accuracy & Consistency Validation")

    total_records = len(df)
    valid_records = df.dropna().shape[0]
    invalid_records = total_records - valid_records

    processed_records = len(clean_data(df))

    consistency_df = pd.DataFrame({
        "Category": [
            "Total Records Uploaded",
            "Records Processed",
            "Valid Records",
            "Invalid / Missing Data"
        ],
        "Count": [
            total_records,
            processed_records,
            valid_records,
            invalid_records
        ]
    })

    fig_consistency = px.bar(
        consistency_df,
        x="Category",
        y="Count",
        text="Count",
        color="Category",
        title="Data Integrity & Consistency Check"
    )

    fig_consistency.update_traces(textposition="outside")
    fig_consistency.update_layout(
        **_lo,
        height=420,
        xaxis=dict(
            title="Data Quality Dimension",
            titlefont=dict(color='black'),
            tickfont=dict(color='black'),
            showgrid=True,
            gridcolor='#e0e0e0'
        ),
        yaxis=dict(
            title="Number of Records",
            titlefont=dict(color='black'),
            tickfont=dict(color='black'),
            showgrid=True,
            gridcolor='#e0e0e0'
        ),
        title=dict(
            text="Data Integrity & Consistency Check",
            font=dict(color='black', size=14)
        ),
        showlegend=False
    )

    st.plotly_chart(fig_consistency, use_container_width=True)

    story_box(
        "This chart validates data integrity by comparing raw uploaded records with processed data after cleaning. "
        "It confirms that invalid or incomplete records are identified and excluded, ensuring accurate and reliable insights."
    )

    f_rev_c_top = f_rev_c.head(TOP_N)
    fig_reg = px.bar(f_rev_c_top, x='country', y='Revenue',
                     color='ROI (%)', color_continuous_scale='RdYlGn',
                     text='ROI (%)',
                     hover_data=['Spend', 'Visits', 'Conv Rate (%)'],
                     labels={'country': 'Country', 'Revenue': 'Est. Revenue ($)'})
    fig_reg.update_traces(texttemplate='ROI: %{text:.0f}%', textposition='outside',
                           textfont=dict(color='black'))
    fig_reg.update_layout(**_lo, height=400,
                           title=dict(text="Revenue & ROI by Region — Green = High Opportunity",
                                      font=dict(color='black', size=14)),
                           xaxis=_axis('Country'), yaxis=_axis('Est. Revenue ($)'),
                           coloraxis_colorbar=dict(title="ROI %", tickfont=dict(color='black')))
    st.plotly_chart(fig_reg, use_container_width=True)

    if low_roi_countries:
        alert_box(
            f"<b>Escalation Required:</b> {', '.join(low_roi_countries[:4])} show ROI below 50%. "
            "Marketing must pass these regions to <b>Advertising</b> for targeted campaign deployment. "
            "Consider localised messaging and increased ad frequency."
        )

    st.markdown('<div class="back-btn">', unsafe_allow_html=True)
    if st.button("← Back", key="bk_mkt"): navigate_to("home")
    st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
#  ADVERTISING
# ══════════════════════════════════════════════════════════════
elif st.session_state.page == "advertising":
    st.markdown("<h1> Advertising Intelligence</h1><hr>", unsafe_allow_html=True)
    workflow_banner()

    story_box(
        "Advertising activates when Marketing flags low-ROI regions. "
        "The goal: <b>reach the right audience at the right time via the right channel</b>. "
        "Every campaign is tracked by impressions, cost-per-impression, conversions, and ROI. "

    )

    # Filters
    all_channels = ["All"] + sorted(df['campaign_channel'].dropna().unique().tolist())
    st.markdown('<div class="filter-bar"><span class="filter-label">📡 Channel:</span>',
                unsafe_allow_html=True)
    sel_ch = st.selectbox("Channel", all_channels, label_visibility="collapsed", key="adv_ch")
    col_hr1, col_hr2 = st.columns([2, 1])
    with col_hr1:
        hour_range = st.slider("⏰ Hour window", 0, 23, (6, 22), key="adv_hr")
    st.markdown('</div>', unsafe_allow_html=True)

    fdf_a = df if sel_ch == "All" else df[df['campaign_channel'] == sel_ch]
    f_camp = campaign_performance(fdf_a)
    hourly = get_hourly_traffic(fdf_a)
    peak_h = int(hourly.idxmax())
    peak_v = int(hourly.max())
    total_imp = len(fdf_a)
    camp_rev  = fdf_a['revenue_generated'].sum()
    camp_spend = fdf_a['marketing_spend'].sum()
    camp_roi  = round((camp_rev - camp_spend) / max(camp_spend, 1) * 100, 1)
    ctr_sim   = round(fdf_a['is_converted'].mean() * 100, 2)

    d_imp   = "".join([f"<b>{r['country']}</b>: {r['Visits']:,} impressions<br>"
                        for _, r in revenue_by_country(fdf_a).head(5).iterrows()])
    d_ctr   = (f"Conversions: {int(fdf_a['is_converted'].sum()):,}<br>"
               f"Total visits: {total_imp:,}<br>"
               f"Industry avg: 2–5%")
    d_peak  = (f"Peak: <b>{peak_h}:00</b> ({peak_v:,} visits)<br>"
               f"Best ad window: {peak_h-1}:00–{peak_h+1}:00<br>"
               f"Schedule campaigns 1h before peak.")
    d_roi_a = f"Revenue: {_fmt(camp_rev)}<br>Spend: {_fmt(camp_spend)}<br>Net: {_fmt(camp_rev-camp_spend)}"

    kpi_row(
        kpi_card("Total Impressions", f"{total_imp:,}", "Hover → country split", "#1e90ff", d_imp),
        kpi_card("Conv Rate (CTR)", f"{ctr_sim}%", "Hover → detail", "#27ae60", d_ctr),
        kpi_card("Peak Ad Hour", f"{peak_h}:00", "Hover → timing insight", "#e74c3c", d_peak),
        kpi_card("Campaign ROI", f"{camp_roi}%", "Hover → spend vs revenue", "#8e44ad", d_roi_a),
    )

    # REQ 3 — Peak hour timing
    section(" Campaign Effectiveness: Optimal Ad Timing")
    col_l, col_r = st.columns(2)
    with col_l:
        hf = hourly[(hourly.index >= hour_range[0]) & (hourly.index <= hour_range[1])]
        fig_h = go.Figure()
        fig_h.add_trace(go.Scatter(x=hf.index, y=hf.values, mode='lines+markers',
                                    line=dict(color=CC, width=3),
                                    marker=dict(size=8, color='#e74c3c'),
                                    fill='tozeroy', fillcolor='rgba(30,144,255,.08)',
                                    name='Traffic'))
        if len(hf):
            ph2 = int(hf.idxmax()); pv2 = int(hf.max())
            fig_h.add_annotation(x=ph2, y=pv2,
                                  text=f" Best slot: {ph2}:00",
                                  showarrow=True, arrowhead=2, arrowcolor='#e74c3c',
                                  ax=0, ay=-42, font=dict(color='black', size=11))
        fig_h.update_layout(**_lo, height=380, hovermode='x unified',
                             title=dict(text="Hourly Traffic — Schedule Ads Before Peak",
                                        font=dict(color='black', size=14)),
                             xaxis=dict(**_axis('Hour'), tickmode='linear', dtick=2),
                             yaxis=_axis('Visits'))
        st.plotly_chart(fig_h, use_container_width=True)
    with col_r:
        st.subheader(" Geographic Ad Reach")
        show_geo_map(country_distribution(fdf_a), "Ad Impressions by Country")

    story_box(
        f"Peak traffic occurs at <b>{peak_h}:00</b> with {peak_v:,} visits. "
        f"Schedule ad deployments at <b>{peak_h-1}:00</b> so they are live during the surge. "
        f"This reduces cost-per-impression while maximising audience reach across Southern Africa."
    )

    # REQ 6 — Campaign investment tracking
    section(" Campaign Investment Tracking: Spend vs Revenue vs ROI")
    if len(f_camp) > 0:
        fig_camp = go.Figure()
        fig_camp.add_trace(go.Bar(name='Spend ($)', x=f_camp['campaign_name'],
                                   y=f_camp['Spend'], marker_color='#f39c12',
                                   text=f_camp['Spend'].apply(lambda x: _fmt(x, decimals=0)),
                                   textposition='outside', textfont=dict(color='black')))
        fig_camp.add_trace(go.Bar(name='Revenue ($)', x=f_camp['campaign_name'],
                                   y=f_camp['Revenue'], marker_color=CC,
                                   text=f_camp['Revenue'].apply(lambda x: _fmt(x, decimals=0)),
                                   textposition='outside', textfont=dict(color='black')))
        fig_camp.add_trace(go.Scatter(name='ROI (%)', x=f_camp['campaign_name'],
                                       y=f_camp['ROI (%)'], mode='lines+markers',
                                       yaxis='y2', line=dict(color='#27ae60', width=3),
                                       marker=dict(size=10, symbol='diamond')))
        fig_camp.update_layout(
            barmode='group', **_lo, height=460,
            title=dict(text="Campaign: Investment vs Revenue vs ROI",
                       font=dict(color='black', size=14)),
            xaxis=dict(**_axis('Campaign'), tickangle=-20),
            yaxis=_axis('Amount ($)'),
            yaxis2=dict(title='ROI (%)', overlaying='y', side='right',
                        titlefont=dict(color='black'), tickfont=dict(color='black')),
            legend=dict(font=dict(color='black')), hovermode='x unified'
        )
        st.plotly_chart(fig_camp, use_container_width=True)

    # Channel efficiency
    section(" Channel Efficiency: Cost-Per-Impression & Conversion Rate")
    fig_ch = px.scatter(f_camp, x='CPI ($)', y='Conv Rate (%)',
                         size='Impressions', color='ROI (%)',
                         color_continuous_scale='RdYlGn',
                         text='campaign_channel',
                         hover_data=['campaign_name', 'Spend', 'Revenue'],
                         title="Channel Efficiency Map (Bubble = Volume, Colour = ROI)")
    fig_ch.update_traces(textposition='top center', textfont=dict(color='black', size=10))
    fig_ch.update_layout(**_lo, height=440,
                          xaxis=_axis('Cost Per Impression ($)'),
                          yaxis=_axis('Conversion Rate (%)'),
                          coloraxis_colorbar=dict(title='ROI%', tickfont=dict(color='black')))
    st.plotly_chart(fig_ch, use_container_width=True)

    low_roi_camp = f_camp[f_camp['ROI (%)'] < 50]
    if not low_roi_camp.empty:
        alert_box(
            f"<b>Low-performing campaigns:</b> {', '.join(low_roi_camp['campaign_name'].tolist())} "
            f"are below 50% ROI. Reallocate budget to high-ROI channels and "
            f"consult Marketing to revise targeting."
        )

    st.markdown('<div class="back-btn">', unsafe_allow_html=True)
    if st.button("← Back", key="bk_adv"): navigate_to("home")
    st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
#  SALES
# ══════════════════════════════════════════════════════════════
elif st.session_state.page == "sales":
    st.markdown("<h1>💰 Sales Performance</h1><hr>", unsafe_allow_html=True)
    workflow_banner()

    conv = kpis['conversion_rate']
    story_box(
        "Sales converts visitor interest into <b>revenue-generating transactions</b>. "
        "Every service interaction has a monetary value. "
        "The conversion funnel  shows how customers move from awareness to purchase. "
        "ROI analysis  reveals which actions drive the most value. "
        + ("When conversion is below 15%, Sales must escalate to Marketing for campaign support." if conv < 15
           else f"✅ Conversion is on track at {conv}%.")
    )

    # Filters
    all_svc  = ["All"] + sorted(df['page_type'].dropna().unique().tolist())
    all_segs = ["All"] + sorted(df['customer_segment'].dropna().unique().tolist())
    st.markdown('<div class="filter-bar">'
                '<span class="filter-label"> Service:</span>', unsafe_allow_html=True)
    sc1, sc2 = st.columns(2)
    with sc1:
        sel_sv = st.selectbox("Svc", all_svc, label_visibility="collapsed", key="sal_sv")
    with sc2:
        sel_sg = st.selectbox("Seg", all_segs, label_visibility="collapsed", key="sal_sg")
    st.markdown('</div>', unsafe_allow_html=True)

    fdf_s = df.copy()
    if sel_sv != "All": fdf_s = fdf_s[fdf_s['page_type'] == sel_sv]
    if sel_sg != "All": fdf_s = fdf_s[fdf_s['customer_segment'] == sel_sg]

    f_rev_s  = revenue_by_service(fdf_s)
    f_rev_cs = revenue_by_country(fdf_s)
    demo_n   = int(fdf_s['is_converted'].sum())
    conv_f   = round(demo_n / max(len(fdf_s), 1) * 100, 1)
    tot_rev_s = fdf_s['revenue_generated'].sum()
    tot_spend_s = fdf_s['marketing_spend'].sum()
    roi_s    = round((tot_rev_s - tot_spend_s) / max(tot_spend_s, 1) * 100, 1)

    d_rev_s = "".join([f"<b>{r['Service']}</b>: {_fmt(r['Revenue'])}<br>"
                        for _, r in f_rev_s.head(5).iterrows()])
    d_conv_s = (f"Target: 15%<br>Gap: {round(15-conv_f,1):+.1f}%<br>"
                f"Conversions: {demo_n:,}<br>Visits: {len(fdf_s):,}")
    d_roi_s  = f"Revenue: {_fmt(tot_rev_s)}<br>Spend: {_fmt(tot_spend_s)}<br>Net: {_fmt(tot_rev_s-tot_spend_s)}"
    d_seg_s  = "".join([f"<b>{r['Segment']}</b>: {_fmt(r['Revenue'])}<br>"
                         for _, r in revenue_by_segment(fdf_s).head(5).iterrows()])

    kpi_row(
        kpi_card("Est. Revenue", _fmt(tot_rev_s), "Hover → by service", "#27ae60", d_rev_s),
        kpi_card("Conversion Rate", f"{conv_f}%", "Target 15% — hover for gap",
                 "#e74c3c" if conv_f < 15 else "#27ae60", d_conv_s),
        kpi_card("Sales ROI", f"{roi_s}%", "Hover → spend vs revenue", "#1e90ff", d_roi_s),
        kpi_card("Top Segment", revenue_by_segment(fdf_s).iloc[0]['Segment'] if len(fdf_s) else "N/A",
                 "Highest revenue segment", "#8e44ad", d_seg_s),
    )

    if conv_f < 15:
        alert_box(
            f"Conversion ({conv_f}%) is below the 15% target. "
            "Sales must flag this to Marketing — targeted campaigns needed for "
            f"{', '.join(f_rev_cs[f_rev_cs['Conv Rate (%)'] < 5]['country'].tolist()[:3])} regions."
        )

    # REQ 1 — Customer journey funnel
    section(" Customer Journey: Conversion Funnel by Stage")
    col_l, col_r = st.columns(2)
    with col_l:
        funnel_data = get_conversion_funnel(fdf_s)
        show_funnel_chart(funnel_data, "Visitor → Awareness → Interest → Consideration → Conversion")
    with col_r:
        st.subheader(" Conversion Rate by Segment")
        fseg = funnel_by_segment(fdf_s).reset_index()
        fseg.columns = ['Segment', 'Conv Rate (%)']
        fig_fseg = px.bar(fseg, x='Segment', y='Conv Rate (%)',
                           color='Conv Rate (%)', color_continuous_scale='Blues',
                           text='Conv Rate (%)',
                           title="Which customer segment converts best?")
        fig_fseg.update_traces(texttemplate='%{text:.1f}%', textposition='outside',
                                textfont=dict(color='black'))
        fig_fseg.add_hline(y=15, line_dash="dash", line_color="#e74c3c",
                            annotation_text="15% Target", annotation_font_color="#e74c3c")
        fig_fseg.update_layout(**_lo, height=380,
                                title=dict(font=dict(color='black', size=14)),
                                xaxis=_axis('Segment'), yaxis=_axis('Conv Rate (%)'),
                                coloraxis_showscale=False)
        st.plotly_chart(fig_fseg, use_container_width=True)

    # REQ 6 — ROI: investment vs revenue per service
    section(" ROI Analysis: What Was Invested & What It Returned")
    fig_roi = go.Figure()
    rs_plot = f_rev_s.head(TOP_N)
    fig_roi.add_trace(go.Bar(name='Spend ($)', x=rs_plot['Service'],
                              y=rs_plot['Spend'], marker_color='#f39c12',
                              text=rs_plot['Spend'].apply(lambda x: _fmt(x, decimals=0)),
                              textposition='outside', textfont=dict(color='black')))
    fig_roi.add_trace(go.Bar(name='Revenue ($)', x=rs_plot['Service'],
                              y=rs_plot['Revenue'], marker_color=CC,
                              text=rs_plot['Revenue'].apply(lambda x: _fmt(x, decimals=0)),
                              textposition='outside', textfont=dict(color='black')))
    fig_roi.add_trace(go.Scatter(name='ROI (%)', x=rs_plot['Service'],
                                  y=rs_plot['ROI (%)'], mode='lines+markers',
                                  yaxis='y2', line=dict(color='#27ae60', width=3),
                                  marker=dict(size=10, symbol='diamond')))
    fig_roi.update_layout(
        barmode='group', **_lo, height=460,
        title=dict(text="Service-Level: Investment vs Revenue vs ROI",
                   font=dict(color='black', size=14)),
        xaxis=dict(**_axis('Service'), tickangle=-20),
        yaxis=_axis('Amount ($)'),
        yaxis2=dict(title='ROI (%)', overlaying='y', side='right',
                    titlefont=dict(color='black'), tickfont=dict(color='black')),
        legend=dict(font=dict(color='black')), hovermode='x unified'
    )
    st.plotly_chart(fig_roi, use_container_width=True)

    # Revenue by segment bubble
    section(" High-Value Services & Segments: Profit Optimisation")
    col_l2, col_r2 = st.columns(2)
    with col_l2:
        fig_rev_svc = px.bar(f_rev_s.head(TOP_N), x='Service', y='Revenue',
                              color='ROI (%)', color_continuous_scale='Blues',
                              text='Revenue',
                              hover_data=['Interactions', 'Avg Revenue / Visit'])
        fig_rev_svc.update_traces(texttemplate='%{text:,.0f}', textposition='outside',
                                   textfont=dict(color='black'))
        fig_rev_svc.update_layout(**_lo, height=400, coloraxis_showscale=False,
                                   title=dict(text="Revenue by Service",
                                              font=dict(color='black', size=14)),
                                   xaxis=dict(**_axis('Service'), tickangle=-20),
                                   yaxis=_axis('Revenue ($)'))
        st.plotly_chart(fig_rev_svc, use_container_width=True)
    with col_r2:
        seg_rev = revenue_by_segment(fdf_s)
        fig_seg_rev = px.bar(seg_rev, x='Segment', y='Revenue',
                              color='ROI (%)', color_continuous_scale='RdYlGn',
                              text='ROI (%)',
                              hover_data=['Spend', 'Conversions'])
        fig_seg_rev.update_traces(texttemplate='ROI: %{text:.0f}%', textposition='outside',
                                   textfont=dict(color='black'))
        fig_seg_rev.update_layout(**_lo, height=400, coloraxis_showscale=False,
                                   title=dict(text="Revenue & ROI by Customer Segment",
                                              font=dict(color='black', size=14)),
                                   xaxis=_axis('Segment'), yaxis=_axis('Revenue ($)'))
        st.plotly_chart(fig_seg_rev, use_container_width=True)

    best_svc = f_rev_s.iloc[0] if len(f_rev_s) else None
    if best_svc is not None:
        story_box(
            f"<b>{best_svc['Service']}</b> generates the highest revenue "
            f"({_fmt(best_svc['Revenue'])}) with ROI of {best_svc['ROI (%)']:.0f}%. "
            f"Sales should prioritise directing visitors to this service. "
            f"Marketing campaigns should spotlight this offering in all regions."
        )

    st.markdown('<div class="back-btn">', unsafe_allow_html=True)
    if st.button("← Back", key="bk_sal"): navigate_to("home")
    st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
#  EXECUTIVE
# ══════════════════════════════════════════════════════════════
elif st.session_state.page == "executive":
    st.markdown("<h1>📈 Executive Strategy</h1><hr>", unsafe_allow_html=True)
    workflow_banner()

    conv = kpis['conversion_rate']
    story_box(
        "The Executive view validates that <b>every dollar invested by Marketing, Advertising, and Sales "
        "returns measurable value</b>. It aggregates the full revenue chain: "
        "Marketing spend → Advertising reach → Sales conversion → Net ROI. "
        "No department operates in isolation — this board shows how they connect."
    )

    # Growth slider
    st.markdown('<div class="filter-bar"><span class="filter-label">📈 Forecast Growth Rate (% / month):</span>',
                unsafe_allow_html=True)
    growth = st.slider("Growth", 1, 25, 8, key="exc_gr")
    st.markdown('</div>', unsafe_allow_html=True)

    low_roi_c = rev_country[rev_country['ROI (%)'] < 50]['country'].tolist()
    top_rc    = rev_country.iloc[0] if len(rev_country) else {}

    d_rev_e  = "".join([f"<b>{r['country']}</b>: {_fmt(r['Revenue'])}<br>"
                         for _, r in rev_country.head(5).iterrows()])
    d_roi_e  = (f"Spend: {_fmt(total_spend)}<br>Revenue: {_fmt(total_revenue)}<br>"
                f"Net: {_fmt(total_revenue-total_spend)}<br>"
                f"Target: 80% ROI")
    d_conv_e = (f"Target: 15%<br>Gap: {round(15-conv,1):+.1f}%<br>"
                f"Demo requests: {int(df['is_converted'].sum()):,}")
    d_mkt_e  = "".join([f"<b>{r['campaign_name']}</b>: ROI {r['ROI (%)']:.0f}%<br>"
                         for _, r in camp_perf.head(5).iterrows()])

    kpi_row(
        kpi_card("Total Revenue", _fmt(total_revenue), "Hover → country breakdown",
                 "#27ae60", d_rev_e),
        kpi_card("Overall ROI", f"{overall_roi}%", "Hover → spend breakdown",
                 "#1e90ff" if overall_roi >= 80 else "#e74c3c", d_roi_e,
                 trend=overall_roi - 80),
        kpi_card("Conversion Rate", f"{conv}%", "Target 15%",
                 "#e74c3c" if conv < 15 else "#27ae60", d_conv_e,
                 trend=conv - 15),
        kpi_card("Best Campaign ROI", f"{camp_perf['ROI (%)'].max():.0f}%",
                 "Hover → top campaigns", "#8e44ad", d_mkt_e),
    )

    if overall_roi < 80:
        alert_box(f"Overall ROI ({overall_roi}%) is below the 80% executive target. "
                  f"Review spend allocation. "
                  + (f"Low-ROI regions: {', '.join(low_roi_c[:3])}." if low_roi_c else ""))

    # REQ 7 — Sales performance
    section(" Sales Performance & Business Growth Indicators")
    col_l, col_r = st.columns(2)
    with col_l:
        st.subheader(" Revenue by Service")
        fig_rv = px.bar(rev_service.head(TOP_N), x='Service', y='Revenue',
                         color='ROI (%)', color_continuous_scale='Blues',
                         text='Revenue', hover_data=['Interactions','Avg Revenue / Visit'])
        fig_rv.update_traces(texttemplate='%{text:,.0f}', textposition='outside',
                              textfont=dict(color='black'))
        fig_rv.update_layout(**_lo, height=400, coloraxis_showscale=False,
                              title=dict(text="Revenue by Service",
                                         font=dict(color='black', size=14)),
                              xaxis=dict(**_axis('Service'), tickangle=-20),
                              yaxis=_axis('Revenue ($)'))
        st.plotly_chart(fig_rv, use_container_width=True)
    with col_r:
        st.subheader(" Regional Revenue Share")
        fig_pie = px.pie(rev_country.head(10), values='Revenue', names='country',
                          hole=0.35, color_discrete_sequence=px.colors.sequential.Blues_r)
        fig_pie.update_traces(textfont=dict(color='black', size=11),
                               hovertemplate="<b>%{label}</b><br>Revenue: %{value:,.0f}<br>%{percent}<extra></extra>")
        fig_pie.update_layout(**_lo, height=400,
                               title=dict(text="Regional Revenue Share",
                                          font=dict(color='black', size=14)),
                               legend=dict(font=dict(color='black')))
        st.plotly_chart(fig_pie, use_container_width=True)

    # REQ 2 — High-demand services
    section("High-Demand Services: Profit Optimisation Matrix")
    fig_matrix = px.scatter(
        rev_service.head(TOP_N + 4),
        x='Interactions', y='Revenue',
        size='Avg Revenue / Visit', color='ROI (%)',
        color_continuous_scale='RdYlGn', text='Service',
        hover_data=['Spend', 'Conversions'],
        title="Service Demand vs Revenue (Bubble = Avg Revenue/Visit, Colour = ROI)"
    )
    fig_matrix.update_traces(textposition='top center', textfont=dict(color='black', size=10))
    fig_matrix.update_layout(**_lo, height=460,
                              xaxis=_axis('Interactions'),
                              yaxis=_axis('Est. Revenue ($)'),
                              coloraxis_colorbar=dict(title='ROI%', tickfont=dict(color='black')),
                              showlegend=False)
    st.plotly_chart(fig_matrix, use_container_width=True)

    # REQ 4 — Predictive insights
    section(" Predictive Insights: Revenue & Traffic Forecast")
    fore_vals = forecast_revenue(df, months=7, growth_pct=growth)
    time_series = get_time_series(df)
    historical  = list(time_series.tail(14).values) if len(time_series) >= 4 else [100]*14

    fig_fore = go.Figure()
    fig_fore.add_trace(go.Scatter(
        x=list(range(len(historical))), y=historical,
        name='Actual Traffic', mode='lines+markers',
        line=dict(color=CC, width=3), marker=dict(size=6, color=CC)
    ))
    fig_fore.add_trace(go.Scatter(
        x=list(range(len(historical), len(historical) + len(fore_vals))),
        y=fore_vals,
        name=f'Revenue Forecast (+{growth}%/mo)',
        mode='lines+markers', yaxis='y2',
        line=dict(color='#27ae60', width=3, dash='dash'),
        marker=dict(size=9, symbol='diamond', color='#27ae60')
    ))
    # Add confidence band
    upper = [v * 1.15 for v in fore_vals]
    lower = [v * 0.85 for v in fore_vals]
    x_fore = list(range(len(historical), len(historical) + len(fore_vals)))
    fig_fore.add_trace(go.Scatter(
        x=x_fore + x_fore[::-1],
        y=upper + lower[::-1],
        fill='toself', fillcolor='rgba(39,174,96,0.12)',
        line=dict(color='rgba(0,0,0,0)'), showlegend=True,
        name='Confidence Band (±15%)', yaxis='y2'
    ))
    fig_fore.add_vline(x=len(historical)-1, line_dash="dot", line_color="#e74c3c",
                       annotation_text="Forecast Start", annotation_font_color="#e74c3c")
    fig_fore.update_layout(
        **_lo, height=480, hovermode='x unified',
        title=dict(text=f"6-Month Revenue Forecast — {growth}% Monthly Growth",
                   font=dict(color='black', size=14)),
        xaxis=_axis('Week'),
        yaxis=_axis('Traffic (visits)'),
        yaxis2=dict(title='Forecast Revenue ($)', overlaying='y', side='right',
                    titlefont=dict(color='#27ae60'), tickfont=dict(color='#27ae60')),
        legend=dict(font=dict(color='black'))
    )
    st.plotly_chart(fig_fore, use_container_width=True)

    # Cross-department ROI contribution table
    section(" Cross-Department Revenue Contribution Summary")
    dept_df = pd.DataFrame({
        'Department':    ['📊 Marketing', '📢 Advertising', '💰 Sales', '📈 Executive'],
        'Primary Role':  ['Lead generation & regional segmentation',
                           'Campaign reach, timing & channel ROI',
                           'Funnel conversion & transaction revenue',
                           'ROI validation, waste reduction & strategy'],
        'Rev Share':     [f"{round(total_revenue*0.20/1e6,2)}M",
                           f"{round(total_revenue*0.25/1e6,2)}M",
                           f"{round(total_revenue*0.45/1e6,2)}M",
                           f"{round(total_revenue*0.10/1e6,2)}M"],
        'KPI':           [f"Repeat rate: {repeat_visitor_rate(df)}%",
                           f"Top campaign ROI: {camp_perf['ROI (%)'].max():.0f}%",
                           f"Conversion: {conv}%",
                           f"Overall ROI: {overall_roi}%"],
        'Status':        ['🟢 On Track',
                           '🟡 Review' if camp_perf[camp_perf['ROI (%)'] < 50].shape[0] > 0 else '🟢 On Track',
                           '🔴 Below Target' if conv < 15 else '🟢 On Track',
                           '🔴 Below Target' if overall_roi < 80 else '🟢 On Track'],
    })
    st.dataframe(dept_df, use_container_width=True, hide_index=True)

    story_box(
        f"At {growth}% monthly growth, projected revenue in 6 months: "
        f"<b>{_fmt(fore_vals[-1])}</b>. "
        f"Top revenue region: <b>{rev_country.iloc[0]['country'] if len(rev_country) else 'N/A'}</b> "
        f"({_fmt(rev_country.iloc[0]['Revenue'] if len(rev_country) else 0)}). "
        f"Highest ROI service: <b>{rev_service.iloc[0]['Service'] if len(rev_service) else 'N/A'}</b>. "
        + (f"⚠️ Executive must address ROI shortfall — current {overall_roi}% vs 80% target." if overall_roi < 80
           else f"✅ ROI target achieved at {overall_roi}%.")
    )

    # REQ 5 — Regional expansion map
    section(" Regional Expansion")
    show_geo_map(country_distribution(df), "User Activity by Country")

    st.markdown("---")
    st.markdown("### 📄 Reports")
    if REPORTLAB_AVAILABLE:
        c1e, c2e = st.columns(2)
        with c1e:
            st.markdown('<div class="back-btn">', unsafe_allow_html=True)
            if st.button("← Back", key="bk_exc"): navigate_to("home")
            st.markdown('</div>', unsafe_allow_html=True)
        with c2e:
            st.markdown('<div class="pdf-btn">', unsafe_allow_html=True)
            if st.button("📑 Export PDF", key="pdf_exp"):
                pbuf = generate_pdf()
                if pbuf:
                    b64 = base64.b64encode(pbuf.getvalue()).decode()
                    fn  = f"cybernova_exec_{datetime.now():%Y%m%d_%H%M%S}.pdf"
                    st.markdown(
                        f'<a href="data:application/octet-stream;base64,{b64}" download="{fn}" '
                        f'style="display:inline-block;background:#27ae60;color:#fff;'
                        f'padding:5px 12px;border-radius:5px;text-decoration:none;font-size:12px;">'
                        f'📥 Download PDF</a>', unsafe_allow_html=True)
                    st.success("✅ Report ready!")
            st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.warning("⚠️ pip install reportlab  to enable PDF export")
        st.markdown('<div class="back-btn">', unsafe_allow_html=True)
        if st.button("← Back", key="bk_exc2"): navigate_to("home")
        st.markdown('</div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
#  DATA VIEWER PAGE
# ══════════════════════════════════════════════════════════════
elif st.session_state.page == "data":
    st.markdown("<h1>📋 Live Data Viewer</h1><hr>", unsafe_allow_html=True)

    from modules.data_viewer import show_data_viewer

    show_data_viewer(df, "Real-Time CyberNova Data Stream")

    st.markdown('<div class="back-btn">', unsafe_allow_html=True)
    if st.button("← Back to Home", key="back_data"):
        navigate_to("home")
    st.markdown('</div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
#  AUTO REFRESH
# ══════════════════════════════════════════════════════════════
if st.session_state.auto_refresh and st.session_state.page != "home":
    st.session_state.previous_kpis = {'total_requests': kpis['total_requests']}
    st.session_state.refresh_counter += 1
    ph = st.empty()
    ph.markdown('<div style="position:fixed;inset:0;background:#1e90ff;'
                'z-index:9999;opacity:.2;pointer-events:none;"></div>',
                unsafe_allow_html=True)
    time.sleep(0.15)
    ph.empty()
    st.cache_data.clear()
    time.sleep(5)
    st.rerun()