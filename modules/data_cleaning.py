# modules/data_cleaning.py
import pandas as pd


def clean_data(df):
    """Clean and prepare the data"""
    # Remove any null values
    df = df.dropna()

    # Ensure correct data types
    if 'bytes_sent' in df.columns:
        df['bytes_sent'] = df['bytes_sent'].astype(int)
    if 'status' in df.columns:
        df['status'] = df['status'].astype(int)

    # Clean string columns
    string_columns = ['client_ip', 'country', 'method', 'url', 'page_type']
    for col in string_columns:
        if col in df.columns:
            df[col] = df[col].str.strip()

    return df