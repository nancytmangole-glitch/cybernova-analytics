# modules/data_loader.py
import pandas as pd
import random
from datetime import datetime, timedelta

# ── Services / Pages ──────────────────────────────────────────────────────────
SERVICE_WEIGHTS = {
     'AI Assistant': 0.15, 'Threat Detection': 0.12,
    'Schedule Demo': 0.08, 'Pricing': 0.07, 'Services': 0.10,
    'Contact': 0.06, 'Login': 0.05, 'About': 0.04, 'Events': 0.03,
    'Predictive Maintenance': 0.03, 'Digital Transformation': 0.02,
    'Infrastructure': 0.02, 'Risk Assessment': 0.02,
    'Cyber Assistant': 0.01, 'Mobile Platform': 0.01, 'Prototype': 0.01,
}

# ── Countries + weights ───────────────────────────────────────────────────────
COUNTRY_WEIGHTS = {
    'South Africa': 0.32, 'Botswana': 0.28, 'Namibia': 0.15,
    'Zimbabwe': 0.08, 'Zambia': 0.05, 'Mozambique': 0.04,
    'Tanzania': 0.03, 'Kenya': 0.02, 'Nigeria': 0.01,
    'United Kingdom': 0.01, 'United States': 0.005,
    'Germany': 0.003, 'India': 0.002,
}

# ── Campaigns ─────────────────────────────────────────────────────────────────
CAMPAIGNS = [
    {'name': 'Q1 Brand Awareness',    'channel': 'Social Media',  'spend': 45000,  'start_offset_days': 28},
    {'name': 'AI Solutions Launch',   'channel': 'Email',         'spend': 62000,  'start_offset_days': 21},
    {'name': 'Threat Intel Promo',    'channel': 'Google Ads',    'spend': 38000,  'start_offset_days': 14},
    {'name': 'SME Cybersec Package',  'channel': 'LinkedIn',      'spend': 55000,  'start_offset_days': 10},
    {'name': 'Demo Drive Campaign',   'channel': 'Email',         'spend': 29000,  'start_offset_days': 6},
    {'name': 'Southern Africa Reach', 'channel': 'Programmatic',  'spend': 71000,  'start_offset_days': 3},
    {'name': 'Enterprise Risk Pitch', 'channel': 'Events',        'spend': 84000,  'start_offset_days': 1},
    {'name': 'Organic / Direct',      'channel': 'Organic',       'spend': 0,      'start_offset_days': 0},
]

# ── Customer Segments ─────────────────────────────────────────────────────────
SEGMENTS = ['Enterprise', 'SME', 'Government', 'Startup', 'NGO', 'Academic']
SEGMENT_WEIGHTS = [0.25, 0.35, 0.15, 0.15, 0.06, 0.04]

# ── Conversion Stages ─────────────────────────────────────────────────────────
STAGE_MAP = {

    'About':                  'Awareness',
    'Events':                 'Awareness',
    'Services':               'Interest',
    'AI Assistant':           'Interest',
    'Threat Detection':       'Interest',
    'Predictive Maintenance': 'Interest',
    'Digital Transformation': 'Interest',
    'Infrastructure':         'Interest',
    'Risk Assessment':        'Interest',
    'Cyber Assistant':        'Interest',
    'Mobile Platform':        'Interest',
    'Prototype':              'Interest',
    'Pricing':                'Consideration',
    'Login':                  'Consideration',
    'Contact':                'Intent',
    'Schedule Demo':          'Conversion',
}

# ── Revenue per service ───────────────────────────────────────────────────────
REVENUE_PER_INTERACTION = {
    'Schedule Demo': 8500, 'AI Assistant': 3200, 'Pricing': 4100,
    'Threat Detection': 2900, 'Digital Transformation': 3600,
    'Risk Assessment': 3100, 'Events': 1800, 'Services': 1400,
    'Infrastructure': 2400, 'Predictive Maintenance': 2700,
    'Cyber Assistant': 2200, 'Mobile Platform': 1500,
    'Contact': 1200, 'Prototype': 900, 'Login': 200,
    'About': 100,
}

# ── IP helpers ────────────────────────────────────────────────────────────────
IP_RANGES = {
    'South Africa':   [('41.0.0.0','41.255.255.255'),('196.0.0.0','196.255.255.255')],
    'Botswana':       [('197.0.0.0','197.255.255.255'),('41.0.0.0','41.255.255.255')],
    'Namibia':        [('41.0.0.0','41.255.255.255')],
    'Zimbabwe':       [('41.0.0.0','41.255.255.255'),('197.0.0.0','197.255.255.255')],
    'Zambia':         [('41.0.0.0','41.255.255.255')],
    'Mozambique':     [('41.0.0.0','41.255.255.255')],
    'Tanzania':       [('41.0.0.0','41.255.255.255')],
    'Kenya':          [('41.0.0.0','41.255.255.255'),('197.0.0.0','197.255.255.255')],
    'Nigeria':        [('41.0.0.0','41.255.255.255'),('197.0.0.0','197.255.255.255')],
    'United Kingdom': [('82.0.0.0','82.255.255.255')],
    'United States':  [('66.0.0.0','66.255.255.255')],
    'Germany':        [('78.0.0.0','78.255.255.255')],
    'India':          [('117.0.0.0','117.255.255.255')],
}

URL_MAP = {
    'Homepage':'/index.html','AI Assistant':'/ai-assistant.php',
    'Threat Detection':'/threat-detection.php','Schedule Demo':'/scheduledemo.php',
    'Pricing':'/pricing.php','Contact':'/contact.html','Services':'/services.html',
    'Login':'/login.php','About':'/about.html','Events':'/events.php',
    'Predictive Maintenance':'/predictive-maintenance.php',
    'Digital Transformation':'/digital-transform.php',
    'Infrastructure':'/infrastructure.php','Risk Assessment':'/risk-assessment.php',
    'Cyber Assistant':'/cyber-assistant.php','Mobile Platform':'/mobile-platform.php',
    'Prototype':'/prototype.php',
}


def _rand_ip(country):
    ranges = IP_RANGES.get(country, [('1.0.0.0','223.255.255.255')])
    s, e = random.choice(ranges)
    sp = [int(x) for x in s.split('.')]
    ep = [int(x) for x in e.split('.')]
    si = (sp[0]<<24)+(sp[1]<<16)+(sp[2]<<8)+sp[3]
    ei = (ep[0]<<24)+(ep[1]<<16)+(ep[2]<<8)+ep[3]
    r  = random.randint(si, ei)
    return f"{(r>>24)&255}.{(r>>16)&255}.{(r>>8)&255}.{r&255}"


def load_data():
    return _generate(random.randint(800, 2000))


def _generate(n):
    now = datetime.now()
    rows = []

    for i in range(n):
        ts = (now - timedelta(seconds=random.randint(0, 300))
              if i < 120
              else now - timedelta(hours=random.uniform(0, 24),
                                   days=random.randint(0, 29)))

        country = random.choices(list(COUNTRY_WEIGHTS), weights=list(COUNTRY_WEIGHTS.values()))[0]
        service = random.choices(list(SERVICE_WEIGHTS), weights=list(SERVICE_WEIGHTS.values()))[0]
        segment = random.choices(SEGMENTS, weights=SEGMENT_WEIGHTS)[0]
        campaign = random.choice(CAMPAIGNS)

        # realistic status distribution
        r = random.random()
        status = 200 if r < .85 else (304 if r < .92 else (404 if r < .96 else (401 if r < .98 else 302)))

        # revenue only on successful conversions
        base_rev = REVENUE_PER_INTERACTION.get(service, 100)
        # enterprise pays more, startup less
        seg_mult = {'Enterprise': 2.5, 'Government': 2.0, 'SME': 1.0,
                    'Startup': 0.6, 'NGO': 0.5, 'Academic': 0.4}.get(segment, 1.0)
        revenue = round(base_rev * seg_mult * random.uniform(0.7, 1.4), 2) if status == 200 else 0

        # marketing spend allocated per visit (campaign total / expected visits)
        mkt_spend_per_visit = round(campaign['spend'] / max(n * SERVICE_WEIGHTS.get(service, 0.05), 1), 4)

        rows.append({
            'date':          ts.strftime('%d/%m/%Y'),
            'time':          ts.strftime('%H:%M:%S'),
            'timestamp':     ts,
            'client_ip':     _rand_ip(country),
            'country':       country,
            'method':        'POST' if service in ['Login','Schedule Demo','AI Assistant'] and random.random()<.5 else 'GET',
            'url':           URL_MAP.get(service, f'/{service.lower().replace(" ","-")}.php'),
            'status':        status,
            'bytes_sent':    random.randint(500, 35000) if status == 200 else random.randint(0, 2000),
            'page_type':     service,
            # ── business attributes ──
            'campaign_name':  campaign['name'],
            'campaign_channel': campaign['channel'],
            'marketing_spend': mkt_spend_per_visit,
            'revenue_generated': revenue,
            'customer_segment':  segment,
            'conversion_stage':  STAGE_MAP.get(service, 'Awareness'),
            'is_converted':      1 if service == 'Schedule Demo' and status == 200 else 0,
        })

    df = pd.DataFrame(rows).sort_values('timestamp', ascending=False).reset_index(drop=True)
    return df