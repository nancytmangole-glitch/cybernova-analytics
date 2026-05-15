import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd


def show_bar_chart(data, title, color="#1e90ff"):
    """Display a bar chart with black text"""
    if isinstance(data, pd.Series):
        df = data.reset_index()
        df.columns = ['Category', 'Value']
    else:
        df = data

    fig = px.bar(df, x=df.columns[0], y=df.columns[1], title=title,
                 color_discrete_sequence=[color], text=df.columns[1])
    fig.update_traces(texttemplate='%{text:.0f}', textposition='outside', textfont=dict(color='black', size=11))
    fig.update_layout(
        title=dict(text=title, font=dict(color='black', size=16)),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(color='black', size=12),
        height=400,
        xaxis=dict(titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11),
                   gridcolor='#e0e0e0', title=df.columns[0]),
        yaxis=dict(titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11),
                   gridcolor='#e0e0e0', title=df.columns[1])
    )
    st.plotly_chart(fig, use_container_width=True)


def show_pie_chart(data, title):
    """Display a pie chart with black text"""
    if isinstance(data, pd.Series):
        df = data.reset_index()
        df.columns = ['Category', 'Value']
    else:
        df = data

    fig = px.pie(df, values=df.columns[1], names=df.columns[0], title=title,
                 hole=0.3, color_discrete_sequence=px.colors.sequential.Blues_r)
    fig.update_traces(textfont=dict(color='black', size=12),
                      textinfo='label+percent',
                      insidetextorientation='radial')
    fig.update_layout(
        title=dict(text=title, font=dict(color='black', size=16)),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(color='black', size=12),
        height=400,
        legend=dict(font=dict(color='black', size=11))
    )
    st.plotly_chart(fig, use_container_width=True)


def show_line_chart(data, title):
    """Display a line chart with black text"""
    if isinstance(data, pd.Series):
        fig = px.line(x=data.index, y=data.values, title=title,
                      labels={'x': 'Date', 'y': 'Requests'})
        fig.add_scatter(x=data.index[-7:], y=data.values[-7:], mode='markers',
                        marker=dict(color='#e74c3c', size=10), name='Last 7 days')
        fig.update_traces(line=dict(color='#1e90ff', width=3))
        fig.update_layout(
            xaxis=dict(titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11),
                       gridcolor='#e0e0e0', title="Date"),
            yaxis=dict(titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11),
                       gridcolor='#e0e0e0', title="Requests")
        )
    else:
        fig = px.line(data, title=title)
        fig.update_layout(
            xaxis=dict(titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11),
                       gridcolor='#e0e0e0'),
            yaxis=dict(titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11),
                       gridcolor='#e0e0e0')
        )

    fig.update_layout(
        title=dict(text=title, font=dict(color='black', size=16)),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(color='black', size=12),
        height=400,
        legend=dict(font=dict(color='black', size=11))
    )
    st.plotly_chart(fig, use_container_width=True)


def show_funnel_chart(data, title):
    """Display a funnel chart with black text"""
    stages = list(data.keys())
    values = list(data.values())

    fig = go.Figure(go.Funnel(
        y=stages,
        x=values,
        textposition="inside",
        textinfo="value+percent initial",
        textfont=dict(color='white', size=12),
        marker=dict(color=["#1e90ff", "#4169e1", "#00ced1", "#20b2aa", "#3cb371"])
    ))
    fig.update_layout(
        title=dict(text=title, font=dict(color='black', size=16)),
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(color='black', size=12),
        height=450,
        yaxis=dict(titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11)),
        xaxis=dict(titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11))
    )
    st.plotly_chart(fig, use_container_width=True)


def show_table(data, title):
    """Display a table with black text"""
    st.subheader(title)
    if isinstance(data, pd.Series):
        df = data.reset_index()
        df.columns = ['Category', 'Count']
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.dataframe(data, use_container_width=True, hide_index=True)


def show_geo_map(data, title):
    """Display a geographic map with black text"""
    if isinstance(data, pd.Series):
        df = data.reset_index()
        df.columns = ['country', 'count']
    else:
        df = data

    country_coords = {
        'South Africa': {'lat': -30.5595, 'lon': 22.9375},
        'Botswana': {'lat': -22.3285, 'lon': 24.6849},
        'Namibia': {'lat': -22.9576, 'lon': 18.4904},
        'Zimbabwe': {'lat': -19.0154, 'lon': 29.1549},
        'Zambia': {'lat': -13.1339, 'lon': 27.8493},
        'Mozambique': {'lat': -18.6657, 'lon': 35.5296},
        'Tanzania': {'lat': -6.3690, 'lon': 34.8888},
        'Kenya': {'lat': -1.2864, 'lon': 36.8172},
        'Nigeria': {'lat': 9.0820, 'lon': 8.6753},
        'United Kingdom': {'lat': 55.3781, 'lon': -3.4360},
        'United States': {'lat': 37.0902, 'lon': -95.7129},
        'Germany': {'lat': 51.1657, 'lon': 10.4515},
        'India': {'lat': 20.5937, 'lon': 78.9629}
    }

    df['lat'] = df['country'].map(lambda x: country_coords.get(x, {'lat': 0})['lat'])
    df['lon'] = df['country'].map(lambda x: country_coords.get(x, {'lon': 0})['lon'])

    fig = go.Figure()

    fig.add_trace(go.Scattergeo(
        lon=df['lon'],
        lat=df['lat'],
        text=df['country'],
        mode='markers',
        marker=dict(
            size=df['count'] / df['count'].max() * 50 + 10,
            color=df['count'],
            colorscale='Viridis',
            showscale=True,
            colorbar=dict(title="User Count", titlefont=dict(color='black', size=12),
                          tickfont=dict(color='black', size=11)),
            line=dict(color='white', width=1)
        ),
        hoverinfo='text',
        hovertext=[f"{c}<br>Visits: {v:,}" for c, v in zip(df['country'], df['count'])]
    ))

    fig.update_layout(
        title=dict(text=title, font=dict(color='black', size=16)),
        geo=dict(
            scope='africa',
            projection_type='mercator',
            showland=True,
            landcolor='#f0f0f0',
            coastlinecolor='#cccccc',
            showocean=True,
            oceancolor='#e0f0ff',
            lataxis=dict(range=[-35, 5]),
            lonaxis=dict(range=[-10, 55])
        ),
        height=500,
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(color='black', size=12)
    )

    st.plotly_chart(fig, use_container_width=True)


def show_hourly_heatmap(data, title):
    """Display hourly traffic with LINE CHART for optimal ad timing"""
    if isinstance(data, pd.Series):
        # Create line chart for hourly data
        fig = px.line(x=data.index, y=data.values, title=title,
                      labels={'x': 'Hour of Day (24h)', 'y': 'Traffic Volume'},
                      markers=True)
        fig.update_traces(line=dict(color='#1e90ff', width=3),
                          marker=dict(size=8, color='#e74c3c', symbol='circle'))

        # Find peak hour
        peak_hour = data.idxmax()
        peak_value = data.max()

        # Add annotation for peak hour
        fig.add_annotation(
            x=peak_hour,
            y=peak_value,
            text=f"Peak: {peak_hour}:00",
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowwidth=2,
            arrowcolor='#e74c3c',
            ax=0,
            ay=-40,
            font=dict(color='black', size=11)
        )

        fig.update_layout(
            title=dict(text=title, font=dict(color='black', size=16)),
            plot_bgcolor='white',
            paper_bgcolor='white',
            font=dict(color='black', size=12),
            height=400,
            xaxis=dict(tickmode='linear', dtick=2, gridcolor='#e0e0e0',
                       titlefont=dict(color='black', size=12), tickfont=dict(color='black', size=11),
                       title="Hour of Day (24h)"),
            yaxis=dict(gridcolor='#e0e0e0', titlefont=dict(color='black', size=12),
                       tickfont=dict(color='black', size=11), title="Traffic Volume")
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.write("No hourly data available")