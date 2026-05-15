# modules/data_viewer.py
import streamlit as st
import pandas as pd


def show_data_viewer(df, title="Live Data Viewer"):
    """Display live data in tabular format with raw and processed views"""

    st.markdown(f"### 📊 {title}")
    st.markdown(f"*Last updated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}* | **Total Records:** {len(df):,}")

    # Create tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["📋 Raw Data", "🔄 Processed Data", "📈 Summary Stats", "🔍 Column Info"])

    with tab1:
        st.markdown("#### Raw Data (as generated)")
        st.markdown("*All original fields from data loader*")

        # Show raw data with all columns
        st.dataframe(
            df,
            use_container_width=True,
            height=400,
            column_config={
                "timestamp": st.column_config.DatetimeColumn("Timestamp"),
                "revenue_generated": st.column_config.NumberColumn("Revenue ($)", format="$%.2f"),
                "marketing_spend": st.column_config.NumberColumn("Marketing Spend ($)", format="$%.4f"),
                "status": st.column_config.NumberColumn("HTTP Status"),
                "bytes_sent": st.column_config.NumberColumn("Bytes Sent", format="%d bytes"),
            }
        )

        # Download button for raw data
        csv_raw = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="⬇️ Download Raw Data (CSV)",
            data=csv_raw,
            file_name=f"cybernova_raw_data_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            key="download_raw"
        )

    with tab2:
        st.markdown("#### Processed Data (Cleaned & Aggregated)")
        st.markdown("*Data after cleaning and processing*")

        # Create processed view with key business columns
        processed_df = df[[
            'date', 'time', 'country', 'page_type', 'customer_segment',
            'conversion_stage', 'campaign_name', 'campaign_channel',
            'revenue_generated', 'marketing_spend', 'is_converted', 'status'
        ]].copy()

        # Format for display
        processed_df['revenue_generated'] = processed_df['revenue_generated'].apply(lambda x: f"${x:,.2f}")
        processed_df['marketing_spend'] = processed_df['marketing_spend'].apply(lambda x: f"${x:,.4f}")
        processed_df['is_converted'] = processed_df['is_converted'].apply(
            lambda x: "✅ Converted" if x == 1 else "❌ Not Converted")

        st.dataframe(
            processed_df,
            use_container_width=True,
            height=400,
            column_config={
                "date": "Date",
                "time": "Time",
                "country": "Country",
                "page_type": "Service",
                "customer_segment": "Customer Type",
                "conversion_stage": "Funnel Stage",
                "campaign_name": "Campaign",
                "campaign_channel": "Channel",
                "revenue_generated": "Revenue",
                "marketing_spend": "Marketing Spend",
                "is_converted": "Converted?",
                "status": "HTTP Status"
            }
        )

        # Download button for processed data
        csv_processed = processed_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="⬇️ Download Processed Data (CSV)",
            data=csv_processed,
            file_name=f"cybernova_processed_data_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            key="download_processed"
        )

    with tab3:
        st.markdown("#### Summary Statistics")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**📊 Record Counts**")
            st.metric("Total Records", f"{len(df):,}")
            st.metric("Unique Visitors", f"{df['client_ip'].nunique():,}")
            st.metric("Unique Countries", f"{df['country'].nunique()}")
            st.metric("Unique Campaigns", f"{df['campaign_name'].nunique()}")

        with col2:
            st.markdown("**💰 Financial Summary**")
            total_revenue = df['revenue_generated'].sum()
            total_spend = df['marketing_spend'].sum()
            st.metric("Total Revenue", f"${total_revenue:,.2f}")
            st.metric("Total Marketing Spend", f"${total_spend:,.2f}")
            st.metric("Net Profit", f"${(total_revenue - total_spend):,.2f}")
            roi = ((total_revenue - total_spend) / total_spend * 100) if total_spend > 0 else 0
            st.metric("Overall ROI", f"{roi:.1f}%")

        st.markdown("---")

        col3, col4 = st.columns(2)

        with col3:
            st.markdown("**🌍 Top Countries by Traffic**")
            top_countries = df['country'].value_counts().head(10)
            st.dataframe(top_countries, use_container_width=True, column_config={"count": "Visits"})

        with col4:
            st.markdown("**📈 Top Services by Demand**")
            top_services = df['page_type'].value_counts().head(10)
            st.dataframe(top_services, use_container_width=True, column_config={"count": "Requests"})

    with tab4:
        st.markdown("#### Column Information")

        col_info = []
        for col in df.columns:
            col_info.append({
                "Column Name": col,
                "Data Type": str(df[col].dtype),
                "Unique Values": df[col].nunique(),
                "Null Count": df[col].isnull().sum(),
                "Sample Value": str(df[col].iloc[0]) if len(df) > 0 else "N/A"
            })

        col_df = pd.DataFrame(col_info)
        st.dataframe(col_df, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("**📖 Field Descriptions**")
        st.markdown("""
        | Field | Description |
        |-------|-------------|
        | `date` | Date of the interaction (DD/MM/YYYY) |
        | `time` | Time of the interaction (HH:MM:SS) |
        | `timestamp` | Full timestamp for sorting |
        | `client_ip` | Anonymized IP address of the visitor |
        | `country` | Geographic location of the visitor |
        | `method` | HTTP method (GET/POST) |
        | `url` | Page URL accessed |
        | `status` | HTTP status code (200=OK, 304=Not Modified, 404=Not Found, etc.) |
        | `bytes_sent` | Data transferred in bytes |
        | `page_type` | Service or page category |
        | `campaign_name` | Marketing campaign that drove the visit |
        | `campaign_channel` | Channel used (Email, Social Media, Google Ads, etc.) |
        | `marketing_spend` | Attributed marketing spend for this visit |
        | `revenue_generated` | Estimated revenue from this interaction |
        | `customer_segment` | Customer type (Enterprise, SME, Government, etc.) |
        | `conversion_stage` | Where user is in the sales funnel |
        | `is_converted` | Whether the user requested a demo |
        """)