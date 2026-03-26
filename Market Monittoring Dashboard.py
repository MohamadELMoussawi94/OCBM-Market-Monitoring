import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import zipfile
import re

# --- PAGE CONFIG ---
st.set_page_config(layout="wide", page_title="Oman BM Market Monitoring Dashboard", page_icon="🇴🇲")

# --- CUSTOM CSS ---
st.markdown("""
    <style>
    .kpi-card { background: #ffffff; padding: 15px; border-radius: 12px; border: 1px solid #e2e8f0; text-align: center; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
    .kpi-value { font-size: 18px; font-weight: bold; color: #1e3a8a; }
    .kpi-label { font-size: 11px; color: #64748b; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; }
    </style>
""", unsafe_allow_html=True)

# --- COORDINATES ---
GOV_COORDS = {
    'مسقط': {'lat': 23.5859, 'lon': 58.4059}, 
    'ظفار': {'lat': 17.0151, 'lon': 54.0924}, 
    'مسندم': {'lat': 26.1555, 'lon': 56.2482}, 
    'البريمي': {'lat': 24.2503, 'lon': 55.8348}, 
    'الداخلية': {'lat': 22.8465, 'lon': 57.5349}, 
    'شمال الباطنة': {'lat': 24.1132, 'lon': 56.7118}, 
    'جنوب الباطنة': {'lat': 23.6335, 'lon': 57.5750}, 
    'شمال الشرقية': {'lat': 22.6289, 'lon': 58.4950}, 
    'جنوب الشرقية': {'lat': 22.1585, 'lon': 59.2736}, 
    'الظاهرة': {'lat': 23.2307, 'lon': 56.5167}, 
    'الوسطى': {'lat': 19.9844, 'lon': 56.2736}
}

# --- UTILS ---
@st.cache_data
def load_zip(uploaded_file):
    if not uploaded_file: return None
    data_dict = {}
    with zipfile.ZipFile(uploaded_file) as z:
        for f_name in z.namelist():
            if f_name.endswith(('.csv', '.xlsx')):
                with z.open(f_name) as f:
                    df = pd.read_csv(f) if f_name.endswith('.csv') else pd.read_excel(f)
                    df.columns = df.columns.str.strip()
                    df = df.applymap(lambda x: x.strip() if isinstance(x, str) else x)
                    data_dict[f_name] = df
    return data_dict

def get_hs4_codes(text):
    if pd.isna(text): return []
    nums = "".join(re.findall(r'\d+', str(text)))
    return [nums[i:i+4] for i in range(0, len(nums), 4) if len(nums[i:i+4]) == 4]

# --- SESSION STATE ---
if "m_dfs" not in st.session_state: st.session_state.m_dfs = None
if "t_dfs" not in st.session_state: st.session_state.t_dfs = None
if "macro_dfs" not in st.session_state: st.session_state.macro_dfs = None

# --- SIDEBAR ---
st.sidebar.title("🛠️ Dashboard Control")
page = st.sidebar.radio("Go to Page:", ["Market Monitoring", "Macroeconomic Overview"])
uploaded_market_zip = st.sidebar.file_uploader("1. Upload Registry & Prices ZIP", type=["zip"])
uploaded_trade_zip = st.sidebar.file_uploader("2. Upload Trade Data ZIP", type=["zip"])
uploaded_macro_zip = st.sidebar.file_uploader("3. Upload Macroeconomic Data ZIP", type=["zip"])
launch_btn = st.sidebar.button("🚀 Launch Dashboard")

if launch_btn:
    if uploaded_market_zip: st.session_state.m_dfs = load_zip(uploaded_market_zip)
    if uploaded_trade_zip: st.session_state.t_dfs = load_zip(uploaded_trade_zip)
    if uploaded_macro_zip: st.session_state.macro_dfs = load_zip(uploaded_macro_zip)

# --- PAGE 1: MARKET MONITORING ---
if page == "Market Monitoring":
    if st.session_state.m_dfs:
        all_dfs = st.session_state.m_dfs
        sector_mapping = {
            "الأسمنت ومنتجات الاسمنت": "قطاع الأسمنت ومنتجات الاسمنت", 
            "الاصباغ": "قطاع الاصباغ", 
            "الألمنيوم": "قطاع الألمنيوم", 
            "الأنابيب": "قطاع الأنابيب", 
            "البلاط والسيراميك والرخام": "قطاع البلاط والسيراميك والرخام", 
            "الحديد والصلب": "قطاع الحديد والصلب", 
            "الكابلات": "قطاع الكابلات"
        }
        pricing_product_map = {
            "الأسمنت ومنتجات الاسمنت": "الاسمنت", 
            "الاصباغ": "الدهانات", 
            "البلاط والسيراميك والرخام": "البلاط", 
            "الحديد والصلب": "الحديد", 
            "الكابلات": "الكوابل", 
            "الألمنيوم": "الألمنيوم", 
            "الأنابيب": "الأنابيب"
        }
        
        st.title("Oman BM Market Monitoring Dashboard")
        selected_sector = st.selectbox("Select Product Sector", list(sector_mapping.keys()))
        df_isic = next((v for k, v in all_dfs.items() if sector_mapping[selected_sector] in k), None)
        df_price = next((v for k, v in all_dfs.items() if "final_pricing_data_dashboard" in k), None)
        final_hs4_list = []

        if df_isic is not None:
            isic_col = next((c for c in df_isic.columns if 'ISIC Code' in c), None)
            hs_col = next((c for c in df_isic.columns if 'Relevant HS code' in c or 'Relevant HS Code' in c), None)
            isics = sorted(list(set(["".join(re.findall(r'\d+', str(x))) for x in df_isic[isic_col].dropna().unique()])))
            raw_hss = df_isic[hs_col].dropna().unique() if hs_col else []
            final_hs4_list = sorted(list(set([h for rh in raw_hss for h in get_hs4_codes(rh)])))

            k1, k2 = st.columns(2)
            with k1: st.markdown(f'<div class="kpi-card"><div class="kpi-label">ISIC Codes</div><div class="kpi-value">{" / ".join(isics)}</div></div>', unsafe_allow_html=True)
            with k2: st.markdown(f'<div class="kpi-card"><div class="kpi-label">HS4 Codes</div><div class="kpi-value">{" / ".join(final_hs4_list)}</div></div>', unsafe_allow_html=True)
            
            reg_cols = ['Company Name (Ar)الاسم باللغة العربية', 'CR Number رقم السجل', 'location عنوان المنشأة - رمز الولاية', 'المدينة الصناعية (مدائن)industrial estate', 'التنظيم الاقتصادي للمنشأة Economic organization', 'الشكل القانوني للمنشأة legal organization']
            st.subheader("Industrial Registry Directory")
            st.dataframe(df_isic[[c for c in reg_cols if c in df_isic.columns]], use_container_width=True, height=200)

        st.divider()

        if df_price is not None:
            search_term = pricing_product_map.get(selected_sector, selected_sector)
            p_base = df_price[df_price['المنتج'].str.contains(search_term, na=False, case=False)]
            if not p_base.empty:
                f1, f2, f3 = st.columns(3)
                with f1: val_desc = st.selectbox("Category", sorted(p_base['الوصف'].unique()))
                with f2:
                    sub_opts = p_base[p_base['الوصف'] == val_desc]['الوصف التفصيلي'].unique()
                    val_sub = st.selectbox("Specification", ["Show All"] + sorted(list(sub_opts)))
                with f3:
                    years = sorted(df_price['السنة'].unique()); sel_years = st.multiselect("Time Period", years, default=[years[-1]])

                mask = (df_price['الوصف'] == val_desc) & (df_price['السنة'].isin(sel_years))
                if val_sub != "Show All": mask &= (df_price['الوصف التفصيلي'] == val_sub)
                df_viz = df_price[mask].copy()

                if not df_viz.empty:
                    st.markdown(f"### Monitoring: {val_desc} Price Dispersion")
                    q1, q3 = df_viz['سعر المبيع'].quantile([0.25, 0.75])
                    mean_v = df_viz['سعر المبيع'].mean()
                    iqr = q3 - q1
                    up_f, lo_f = q3 + (1.5 * iqr), q1 - (1.5 * iqr)
                    
                    def get_cat(val): return 'Outlier (Purple)' if (val > up_f or val < lo_f) else ('High Price (>Q3 Red)' if val > q3 else ('Low Price (<Q1 Green)' if val < q1 else 'Market Range (Blue)'))
                    df_viz['Price Category'] = df_viz['سعر المبيع'].apply(get_cat)
                    c_map = {'Outlier (Purple)': '#a855f7', 'High Price (>Q3 Red)': '#ef4444', 'Low Price (<Q1 Green)': '#22c55e', 'Market Range (Blue)': '#3b82f6'}
                    
                    fig_scatter = px.scatter(df_viz, x='إسم الشركة', y='سعر المبيع', color='Price Category', color_discrete_map=c_map, hover_data=['إسم الشركة', 'المحافظة', 'الوصف التفصيلي', 'السنة'], height=500)
                    fig_scatter.add_hline(y=mean_v, line_dash="solid", line_color="black", annotation_text="Mean")
                    fig_scatter.add_hline(y=q3, line_dash="dash", line_color="#ef4444", annotation_text="Q3")
                    fig_scatter.add_hline(y=q1, line_dash="dash", line_color="#22c55e", annotation_text="Q1")
                    
                    fig_scatter.update_xaxes(showticklabels=False); st.plotly_chart(fig_scatter, use_container_width=True)

                    c1, c2 = st.columns(2)
                    with c1:
                        trend = df_price[df_price['الوصف'] == val_desc].groupby('السنة')['سعر المبيع'].mean().reset_index()
                        fig_trend = px.line(trend, x='السنة', y='سعر المبيع', markers=True, title="Average Price Trend")
                        fig_trend.update_xaxes(dtick=1, tickformat="d"); st.plotly_chart(fig_trend, use_container_width=True)
                    with c2:
                        gov_p = df_viz.groupby('المحافظة')['سعر المبيع'].mean().reset_index().sort_values('سعر المبيع')
                        st.plotly_chart(px.bar(gov_p, x='المحافظة', y='سعر المبيع', color='سعر المبيع', color_continuous_scale='Reds', title="Pricing by Governorate"), use_container_width=True)

                    st.divider()
                    st.subheader("📍 Regional Density & Concentration")
                    geo_agg = df_viz.groupby('المحافظة').agg({'إسم الشركة': lambda x: "<br>".join(sorted(list(set(x)))[:15]), 'المنتج': 'count'}).reset_index().rename(columns={'المنتج': 'Count', 'إسم الشركة': 'Companies'})
                    geo_agg['lat'] = geo_agg['المحافظة'].map(lambda x: GOV_COORDS.get(x, {}).get('lat'))
                    geo_agg['lon'] = geo_agg['المحافظة'].map(lambda x: GOV_COORDS.get(x, {}).get('lon'))
                    fig_map = px.scatter_mapbox(geo_agg.dropna(subset=['lat']), lat="lat", lon="lon", size="Count", color="Count", color_continuous_scale=px.colors.sequential.YlOrRd, size_max=40, zoom=5, mapbox_style="carto-positron", hover_name="المحافظة", hover_data={"lat": False, "lon": False, "Count": True, "Companies": True}, height=550)
                    st.plotly_chart(fig_map, use_container_width=True)

        if st.session_state.t_dfs:
            st.divider(); st.header("🌍 Trade Performance (Imports & Exports)")
            t_dfs = st.session_state.t_dfs
            m_exp = next((v for k, v in t_dfs.items() if "Materials Exports" in k), None)
            m_imp = next((v for k, v in t_dfs.items() if "Materials Imports" in k), None)
            mo_exp = next((v for k, v in t_dfs.items() if "Exports.xlsx" in k or k == "Exports.xlsx - Exports.csv"), None)
            mo_imp = next((v for k, v in t_dfs.items() if "Imports.xlsx" in k or k == "Imports.xlsx - Imports.csv"), None)

            if m_exp is not None and m_imp is not None and final_hs4_list:
                m_exp['HS_6DG'] = m_exp['HS_6DG'].astype(str)
                m_imp['HS_6DG'] = m_imp['HS_6DG'].astype(str)
                rel_hs6_df = m_exp[m_exp['HS_6DG'].str.startswith(tuple(final_hs4_list))][['HS_6DG', 'ENG_DESC']].drop_duplicates()
                hs6_options = {row['HS_6DG']: f"{row['HS_6DG']} - {row['ENG_DESC']}" for _, row in rel_hs6_df.iterrows()}
                
                if hs6_options:
                    sel_hs6 = st.multiselect("Select HS6 Product Categories", list(hs6_options.keys()), format_func=lambda x: hs6_options[x], default=list(hs6_options.keys())[:1])
                    t1, t2 = st.tabs(["Country Distribution (HS6)", "Monthly Trade Trends (HS8+)"])
                    with t1:
                        v_cols = [c for c in m_exp.columns if "Value in OMR" in c]
                        years = sorted([re.search(r'\d{4}', c).group() for c in v_cols])
                        sel_year = st.selectbox("Select Year", years, index=len(years)-1)
                        target = f"{sel_year} (Value in OMR)"
                        c_exp = m_exp[m_exp['HS_6DG'].isin(sel_hs6)].groupby('COUNTRY')[target].sum().reset_index()
                        c_imp = m_imp[m_imp['HS_6DG'].isin(sel_hs6)].groupby('COUNTRY')[target].sum().reset_index()
                        col_v1, col_v2 = st.columns(2)
                        with col_v1: st.plotly_chart(px.bar(c_exp.sort_values(target), x=target, y='COUNTRY', orientation='h', title=f"Exports by Destination ({sel_year})", color_discrete_sequence=['#1e3a8a']), use_container_width=True)
                        with col_v2: st.plotly_chart(px.bar(c_imp.sort_values(target), x=target, y='COUNTRY', orientation='h', title=f"Imports by Source ({sel_year})", color_discrete_sequence=['#ef4444']), use_container_width=True)

                    with t2:
                        if mo_exp is not None and mo_imp is not None:
                            mo_exp['رمز النظام المنسق'] = mo_exp['رمز النظام المنسق'].astype(str)
                            mo_imp['رمز النظام المنسق'] = mo_imp['رمز النظام المنسق'].astype(str)
                            desc_col = 'الوصف الإحصائي لرمز النظام المنسق باللغة العربية'
                            rel_mo_exp = mo_exp[mo_exp['رمز النظام المنسق'].str.startswith(tuple(sel_hs6))]
                            rel_mo_imp = mo_imp[mo_imp['رمز النظام المنسق'].str.startswith(tuple(sel_hs6))]
                            hs8_map = pd.concat([rel_mo_exp[['رمز النظام المنسق', desc_col]], rel_mo_imp[['رمز النظام المنسق', desc_col]]]).drop_duplicates()
                            hs8_options = {row['رمز النظام المنسق']: f"{row['رمز النظام المنسق']} - {row[desc_col]}" for _, row in hs8_map.iterrows()}
                            if hs8_options:
                                sel_hs8 = st.multiselect("Filter by 8-Digit Code", list(hs8_options.keys()), format_func=lambda x: hs8_options[x], default=list(hs8_options.keys())[:1])
                                df_trend_exp = rel_mo_exp[rel_mo_exp['رمز النظام المنسق'].isin(sel_hs8)].groupby('الشهر')['القيمة (ر.ع)'].sum().reset_index()
                                df_trend_imp = rel_mo_imp[rel_mo_imp['رمز النظام المنسق'].isin(sel_hs8)].groupby('الشهر')['القيمة (ر.ع)'].sum().reset_index()
                                fig_trade = go.Figure()
                                fig_trade.add_trace(go.Scatter(x=pd.to_datetime(df_trend_exp['الشهر']), y=df_trend_exp['القيمة (ر.ع)'], name='Exports', line=dict(color='#1e3a8a', width=3)))
                                fig_trade.add_trace(go.Scatter(x=pd.to_datetime(df_trend_imp['الشهر']), y=df_trend_imp['القيمة (ر.ع)'], name='Imports', line=dict(color='#ef4444', width=3)))
                                fig_trade.update_layout(title="Trade Value Trend (2018-2025)", xaxis_title="Timeline", yaxis_title="Value (OMR)", hovermode="x unified")
                                st.plotly_chart(fig_trade, use_container_width=True)
    else:
        st.info("Dashboard initialized. Please upload data and click 'Launch' to begin.")

# --- PAGE 2: MACROECONOMIC OVERVIEW ---
elif page == "Macroeconomic Overview":
    st.title("🇴🇲 Macroeconomic Overview")
    if st.session_state.macro_dfs:
        dfs = st.session_state.macro_dfs
        
        # Section 1: Economic Growth & Structure
        st.header("1. Economic Growth & Structure")
        m1, m2 = st.columns(2)
        with m1:
            f_gdp = next((v for k, v in dfs.items() if "GDP growth" in k), None)
            if f_gdp is not None:
                df_gdp = f_gdp.iloc[1:].copy().iloc[:, :2]
                df_gdp.columns = ['Year', 'Growth Rate']; df_gdp['Growth Rate'] = pd.to_numeric(df_gdp['Growth Rate'], errors='coerce')
                st.plotly_chart(px.line(df_gdp, x='Year', y='Growth Rate', markers=True, title="GDP Annual Growth Rate (%)"), use_container_width=True)
        with m2:
            f_struct = next((v for k, v in dfs.items() if "Percentage of oil and non-oil" in k), None)
            if f_struct is not None:
                df_struct = f_struct.iloc[1:].copy().iloc[:, :3]
                df_struct.columns = ['Year', 'Oil Activities', 'Non-Oil Activities']
                df_struct = df_struct.melt(id_vars='Year', var_name='Sector', value_name='Contribution')
                df_struct['Contribution'] = pd.to_numeric(df_struct['Contribution'], errors='coerce') * 100
                st.plotly_chart(px.area(df_struct, x='Year', y='Contribution', color='Sector', title="Economic Structure (Oil vs Non-Oil %)"), use_container_width=True)

        # Section 2: External Sector & Trade Dynamics
        st.header("2. External Sector & Trade Dynamics")
        e1, e2 = st.columns(2)
        with e1:
            f_ti = next((v for k, v in dfs.items() if "Foreign trade indicators" in k), None)
            if f_ti is not None:
                years = f_ti.iloc[0, 1:].values; bm_e = f_ti.iloc[1, 1:].values; tot_e = f_ti.iloc[2, 1:].values
                df_ti = pd.DataFrame({'Year': years, 'BM Exports': bm_e, 'Total Exports': tot_e}).melt(id_vars='Year')
                df_ti['value'] = pd.to_numeric(df_ti['value'], errors='coerce')
                st.plotly_chart(px.line(df_ti, x='Year', y='value', color='variable', title="Trade Indicators (Value in OMR)"), use_container_width=True)
        with e2:
            f_bm = next((v for k, v in dfs.items() if "building materials exports" in k), None)
            if f_bm is not None:
                years = f_bm.iloc[0, 1:].values; df_bm = f_bm.iloc[2:].copy(); df_bm.columns = ['Sector'] + list(years)
                df_bm = df_bm.melt(id_vars='Sector', var_name='Year', value_name='Value'); df_bm['Value'] = pd.to_numeric(df_bm['Value'], errors='coerce')
                st.plotly_chart(px.bar(df_bm, x='Year', y='Value', color='Sector', title="BM Exports by Sector (2010-2024)"), use_container_width=True)

        # Section 3: Investment & Business Environment
        st.header("3. Investment & Business Environment")
        i1, i2 = st.columns(2)
        with i1:
            f_fdi = next((v for k, v in dfs.items() if "FDI.xlsx" in k), None)
            if f_fdi is not None:
                df_fdi = f_fdi.iloc[1:].copy().iloc[:, :2]
                df_fdi.columns = ['Year', 'FDI Value']
                df_fdi['FDI Value'] = pd.to_numeric(df_fdi['FDI Value'], errors='coerce')
                st.plotly_chart(px.line(df_fdi, x='Year', y='FDI Value', title="Total FDI Inflow (Million OMR)", markers=True), use_container_width=True)
        with i2:
            f_fdis = next((v for k, v in dfs.items() if "FDI per sector" in k), None)
            if f_fdis is not None:
                df_fdis = f_fdis.iloc[1:].copy().iloc[:, :2]
                df_fdis.columns = ['Sector', 'Value']
                df_fdis['Value'] = pd.to_numeric(df_fdis['Value'], errors='coerce')
                st.plotly_chart(px.pie(df_fdis, names='Sector', values='Value', title="FDI Distribution by Sector"), use_container_width=True)

        i3, i4 = st.columns(2)
        with i3:
            f_bank = next((v for k, v in dfs.items() if "banking credit by sector" in k), None)
            if f_bank is not None:
                df_bank = f_bank.iloc[1:].copy().iloc[:, :2]
                df_bank.columns = ['Sector', 'Credit']
                df_bank['Credit'] = pd.to_numeric(df_bank['Credit'], errors='coerce')
                st.plotly_chart(px.bar(df_bank, x='Sector', y='Credit', title="Banking Credit by Sector", color='Credit'), use_container_width=True)
        with i4:
            f_sme = next((v for k, v in dfs.items() if "SME and percentage" in k), None)
            if f_sme is not None:
                df_sme = f_sme.iloc[1:].copy().iloc[:, :2]
                df_sme.columns = ['Sector', 'Count']
                df_sme['Count'] = pd.to_numeric(df_sme['Count'], errors='coerce')
                st.plotly_chart(px.bar(df_sme, x='Sector', y='Count', title="SMEs Distribution by Sector", color_discrete_sequence=['#22c55e']), use_container_width=True)

        i5, i6 = st.columns(2)
        with i5:
            f_riyada = next((v for k, v in dfs.items() if "riyada card holders" in k), None)
            if f_riyada is not None:
                df_rc = f_riyada.iloc[1:].copy().iloc[:, :2]
                df_rc.columns = ['Sector', 'Holders']
                df_rc['Holders'] = pd.to_numeric(df_rc['Holders'], errors='coerce')
                st.plotly_chart(px.pie(df_rc, names='Sector', values='Holders', title="Riyada Card Holders (Entrepreneurship Proxy)"), use_container_width=True)
        with i6:
            f_fz_lic = next((v for k, v in dfs.items() if "free zones agreements" in k), None)
            if f_fz_lic is not None:
                df_fzl = f_fz_lic.iloc[1:].copy().iloc[:, :2]
                df_fzl.columns = ['Zone', 'Licenses']
                df_fzl['Licenses'] = pd.to_numeric(df_fzl['Licenses'], errors='coerce')
                st.plotly_chart(px.bar(df_fzl, x='Zone', y='Licenses', title="Free Zones - Active Licenses/Agreements"), use_container_width=True)

        i7, i8 = st.columns(2)
        with i7:
            f_fz_inv = next((v for k, v in dfs.items() if "investments free zones" in k), None)
            if f_fz_inv is not None:
                df_fzi = f_fz_inv.iloc[1:].copy().iloc[:, :2]
                df_fzi.columns = ['Zone', 'Investment']
                df_fzi['Investment'] = pd.to_numeric(df_fzi['Investment'], errors='coerce')
                st.plotly_chart(px.bar(df_fzi, x='Zone', y='Investment', title="Free Zones - Investment Levels (Million OMR)", color='Investment'), use_container_width=True)
        with i8:
            f_fz_space = next((v for k, v in dfs.items() if "free zones space" in k), None)
            if f_fz_space is not None:
                df_fzs = f_fz_space.iloc[1:].copy().iloc[:, :2]
                df_fzs.columns = ['Zone', 'Utilized Space']
                df_fzs['Utilized Space'] = pd.to_numeric(df_fzs['Utilized Space'], errors='coerce')
                st.plotly_chart(px.pie(df_fzs, names='Zone', values='Utilized Space', title="Free Zones - Space Utilization"), use_container_width=True)

        # Section 4: Labor Market & Employment
        st.header("4. Labor Market & Employment")
        l1, l2 = st.columns(2)
        with l1:
            f_fz_work = next((v for k, v in dfs.items() if "workers free zones" in k), None)
            if f_fz_work is not None:
                # Cleaning and reshaping data for breakdown
                df_fzw = f_fz_work.iloc[1:].copy().iloc[:, :3]
                df_fzw.columns = ['Zone', 'National', 'Expat']
                df_fzw = df_fzw[~df_fzw['Zone'].str.contains('الإجمالي|Total', na=False)]
                df_fzw = df_fzw.melt(id_vars='Zone', var_name='Type', value_name='Count')
                df_fzw['Count'] = pd.to_numeric(df_fzw['Count'], errors='coerce')
                st.plotly_chart(px.bar(df_fzw, x='Zone', y='Count', color='Type', barmode='group', title="Workers in Free Zones by Type (2024)"), use_container_width=True)
        
        with l2:
            f_oman = next((v for k, v in dfs.items() if "Omanization rate" in k), None)
            if f_oman is not None:
                df_om = f_oman.iloc[2:].copy().iloc[:, [0, 1, 2, 4]]
                df_om.columns = ['Zone', 'National', 'Expat', 'Rate']
                df_om['Rate'] = df_om['Rate'].astype(str).str.replace('%', '').str.replace(',', '.').pipe(pd.to_numeric, errors='coerce')
                # For non-percentage decimal inputs
                df_om.loc[df_om['Rate'] < 1, 'Rate'] *= 100
                st.plotly_chart(px.bar(df_om.dropna(subset=['Rate']), x='Zone', y='Rate', title="Omanization Rate in Free Zones (%)", color='Rate', color_continuous_scale='Blues'), use_container_width=True)

    else:
        st.info("Dashboard initialized. Please upload data and click 'Launch' to begin.")