# modules/analysis.py
import pandas as pd
import numpy as np


# ── Core KPIs ────────────────────────────────────────────────────────────────
def get_kpis(df):
    total = len(df)
    conversions = df['is_converted'].sum() if 'is_converted' in df.columns else 0
    conv_rate = round(conversions / max(total, 1) * 100, 2)
    total_rev = df['revenue_generated'].sum() if 'revenue_generated' in df.columns else 0
    total_spend = df['marketing_spend'].sum() if 'marketing_spend' in df.columns else 1
    roi = round((total_rev - total_spend) / max(total_spend, 1) * 100, 1)
    return {
        'total_requests':   total,
        'top_service':      df['page_type'].mode()[0] if not df.empty else 'N/A',
        'top_country':      df['country'].mode()[0]   if not df.empty else 'N/A',
        'conversion_rate':  conv_rate,
        'unique_visitors':  df['client_ip'].nunique() if 'client_ip' in df.columns else 0,
        'total_revenue':    round(total_rev, 2),
        'total_spend':      round(total_spend, 2),
        'overall_roi':      roi,
    }


# ── Demand / Distribution ─────────────────────────────────────────────────────
def service_demand(df):
    return df['page_type'].value_counts()

def country_distribution(df):
    return df['country'].value_counts()


# ── Revenue helpers ───────────────────────────────────────────────────────────
def revenue_by_country(df):
    """Revenue, spend, ROI, visits per country."""
    grp = df.groupby('country').agg(
        Revenue=('revenue_generated', 'sum'),
        Spend=('marketing_spend', 'sum'),
        Visits=('page_type', 'count'),
        Conversions=('is_converted', 'sum'),
    ).reset_index()
    grp['ROI (%)'] = ((grp['Revenue'] - grp['Spend']) / grp['Spend'].replace(0, 1) * 100).round(1)
    grp['Conv Rate (%)'] = (grp['Conversions'] / grp['Visits'] * 100).round(1)
    return grp.sort_values('Revenue', ascending=False)

def revenue_by_service(df):
    grp = df.groupby('page_type').agg(
        Revenue=('revenue_generated', 'sum'),
        Spend=('marketing_spend', 'sum'),
        Interactions=('page_type', 'count'),
        Conversions=('is_converted', 'sum'),
    ).reset_index().rename(columns={'page_type': 'Service'})
    grp['ROI (%)'] = ((grp['Revenue'] - grp['Spend']) / grp['Spend'].replace(0, 1) * 100).round(1)
    grp['Avg Revenue / Visit'] = (grp['Revenue'] / grp['Interactions']).round(2)
    return grp.sort_values('Revenue', ascending=False)

def revenue_by_segment(df):
    grp = df.groupby('customer_segment').agg(
        Revenue=('revenue_generated', 'sum'),
        Spend=('marketing_spend', 'sum'),
        Visits=('page_type', 'count'),
        Conversions=('is_converted', 'sum'),
    ).reset_index().rename(columns={'customer_segment': 'Segment'})
    grp['ROI (%)'] = ((grp['Revenue'] - grp['Spend']) / grp['Spend'].replace(0, 1) * 100).round(1)
    return grp.sort_values('Revenue', ascending=False)


# ── Campaign analytics ────────────────────────────────────────────────────────
def campaign_performance(df):
    grp = df.groupby(['campaign_name', 'campaign_channel']).agg(
        Impressions=('page_type', 'count'),
        Revenue=('revenue_generated', 'sum'),
        Spend=('marketing_spend', 'sum'),
        Conversions=('is_converted', 'sum'),
    ).reset_index()
    grp['ROI (%)'] = ((grp['Revenue'] - grp['Spend']) / grp['Spend'].replace(0, 1) * 100).round(1)
    grp['CPI ($)'] = (grp['Spend'] / grp['Impressions'].replace(0, 1)).round(4)   # cost per impression
    grp['Conv Rate (%)'] = (grp['Conversions'] / grp['Impressions'].replace(0, 1) * 100).round(2)
    return grp.sort_values('Revenue', ascending=False)


# ── Conversion funnel ─────────────────────────────────────────────────────────
def get_conversion_funnel(df):
    stage_order = ['Awareness', 'Interest', 'Consideration', 'Intent', 'Conversion']
    counts = df['conversion_stage'].value_counts()
    return {s: int(counts.get(s, 0)) for s in stage_order}

def funnel_by_segment(df):
    """Conversion rate per customer segment."""
    return df.groupby('customer_segment')['is_converted'].mean().mul(100).round(1).sort_values(ascending=False)


# ── Behaviour patterns ────────────────────────────────────────────────────────
def get_time_series(df):
    if 'timestamp' in df.columns:
        ts = pd.to_datetime(df['timestamp'], errors='coerce')
        return ts.dt.date.value_counts().sort_index()
    dates = pd.date_range(end=pd.Timestamp.today(), periods=30, freq='D')
    return pd.Series(np.random.randint(100, 500, 30), index=dates)

def get_hourly_traffic(df):
    if 'time' in df.columns:
        hour = pd.to_datetime(df['time'], format='%H:%M:%S', errors='coerce').dt.hour
        counts = hour.value_counts()
        base = pd.Series(0, index=range(24))
        base.update(counts)
        return base
    return pd.Series([0]*24, index=range(24))

def repeat_visitor_rate(df):
    visits = df['client_ip'].value_counts()
    repeats = (visits > 1).sum()
    return round(repeats / max(len(visits), 1) * 100, 1)


# ── Predictive helpers ────────────────────────────────────────────────────────
def forecast_revenue(df, months=6, growth_pct=8):
    """Simple linear extrapolation from recent weekly revenue."""
    weekly_rev = df.groupby(pd.to_datetime(df['timestamp'], errors='coerce').dt.isocalendar().week)['revenue_generated'].sum()
    base = float(weekly_rev.tail(4).mean()) if len(weekly_rev) >= 4 else df['revenue_generated'].mean() * 50
    return [round(base * (1 + i * growth_pct / 100), 2) for i in range(months + 1)]

def top_acquisition_channels(df):
    return df.groupby('campaign_channel').agg(
        Visits=('page_type','count'),
        Revenue=('revenue_generated','sum'),
        Conversions=('is_converted','sum'),
    ).reset_index().sort_values('Revenue', ascending=False)