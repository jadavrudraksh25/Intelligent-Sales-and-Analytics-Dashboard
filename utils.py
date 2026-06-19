import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


@st.cache_data
def load_and_clean_data(file_path: str) -> pd.DataFrame:
    """Load and process any dataset with the standard columns."""
    df = pd.read_csv(file_path)

    df.drop_duplicates(inplace=True)
    df.dropna(inplace=True)

    df["Order Date"] = pd.to_datetime(df["Order Date"], dayfirst=True, errors="coerce")
    df.dropna(subset=["Order Date"], inplace=True)

    df["Month"]      = df["Order Date"].dt.month_name()
    df["Month_Num"]  = df["Order Date"].dt.month
    df["Year"]       = df["Order Date"].dt.year
    df["Quarter"]    = df["Order Date"].dt.quarter
    df["Month_Year"] = df["Order Date"].dt.to_period("M").astype(str)
    df["Profit Margin %"] = (df["Profit"] / df["Sales"]) * 100

    return df


def get_filtered_data(df, regions, categories, salespersons, date_range):
    filtered = df.copy()
    if regions:
        filtered = filtered[filtered["Region"].isin(regions)]
    if categories:
        filtered = filtered[filtered["Category"].isin(categories)]
    if salespersons:
        filtered = filtered[filtered["Customer Name"].isin(salespersons)]
    if date_range and len(date_range) == 2:
        s, e = date_range
        filtered = filtered[
            (filtered["Order Date"].dt.date >= s) &
            (filtered["Order Date"].dt.date <= e)
        ]
    elif date_range and len(date_range) == 1:
        filtered = filtered[filtered["Order Date"].dt.date >= date_range[0]]
    return filtered


# ─────────────────────────────────────────────────────────────────────────────
# Public overview
# ─────────────────────────────────────────────────────────────────────────────

def plot_public_overview(df):
    cat_sales = df.groupby("Category")["Sales"].sum().reset_index()
    fig = px.pie(
        cat_sales, values="Sales", names="Category",
        title="Quick Glance: Sales Distribution by Category",
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    st.plotly_chart(fig, use_container_width=True)

    # Chart description
    top_cat  = cat_sales.loc[cat_sales["Sales"].idxmax(), "Category"]
    top_pct  = cat_sales["Sales"].max() / cat_sales["Sales"].sum() * 100
    st.info(
        f"📊 **Category Sales Overview:** The **{top_cat}** category dominates with "
        f"**{top_pct:.1f}%** of total sales revenue. "
        f"There are **{len(cat_sales)}** distinct categories contributing to the overall sales mix. "
        f"This snapshot gives a quick sense of where revenue is concentrated across the product portfolio."
    )


# ─────────────────────────────────────────────────────────────────────────────
# KPI Metrics
# ─────────────────────────────────────────────────────────────────────────────

def show_kpi_metrics(df):
    if df.empty:
        st.warning("⚠️ No data available for the selected filters.")
        return

    col1, col2, col3, col4 = st.columns(4)
    col5, col6 = st.columns(2)

    total_revenue  = df["Sales"].sum()
    total_profit   = df["Profit"].sum()
    total_orders   = len(df)
    avg_order_val  = total_revenue / total_orders if total_orders > 0 else 0
    profit_margin  = (total_profit / total_revenue * 100) if total_revenue > 0 else 0

    years  = sorted(df["Year"].unique())
    growth = 0.0
    if len(years) > 1:
        ty = df[df["Year"] == years[-1]]["Sales"].sum()
        ly = df[df["Year"] == years[-2]]["Sales"].sum()
        if ly > 0:
            growth = (ty - ly) / ly * 100

    col1.metric("Total Revenue",    f"₹{total_revenue:,.0f}")
    col2.metric("Total Profit",     f"₹{total_profit:,.0f}")
    col3.metric("Total Orders",     f"{total_orders:,}")
    col4.metric("Avg Order Value",  f"₹{avg_order_val:,.2f}")
    col5.metric("Profit Margin %",  f"{profit_margin:.2f}%")
    col6.metric("Sales Growth %",   f"{growth:.2f}%")


# ─────────────────────────────────────────────────────────────────────────────
# Time Series
# ─────────────────────────────────────────────────────────────────────────────

def plot_time_series(df):
    if df.empty:
        st.warning("No data available for time series analysis.")
        return
    st.subheader("📅 Monthly Sales & Profit Trend")

    monthly = (
        df.groupby("Month_Year")
        .agg({"Sales": "sum", "Profit": "sum"})
        .reset_index()
        .sort_values("Month_Year")
    )

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=monthly["Month_Year"], y=monthly["Sales"],
        name="Revenue", mode="lines+markers",
        line=dict(color="royalblue", width=3), marker=dict(size=8),
    ))
    fig.add_trace(go.Scatter(
        x=monthly["Month_Year"], y=monthly["Profit"],
        name="Profit", mode="lines+markers",
        line=dict(color="steelblue", width=3, dash="dash"),
        marker=dict(size=8), yaxis="y2",
    ))
    fig.update_layout(
        title="Revenue vs Profit Monthly Progression",
        xaxis_title="Month-Year",
        yaxis=dict(title=dict(text="Revenue (INR)", font=dict(color="royalblue")),
                   tickfont=dict(color="royalblue")),
        yaxis2=dict(title=dict(text="Profit (INR)", font=dict(color="steelblue")),
                    tickfont=dict(color="steelblue"),
                    overlaying="y", side="right"),
        legend=dict(x=0, y=1.1, orientation="h"),
        hovermode="x unified", template="plotly_white",
    )
    st.plotly_chart(fig, use_container_width=True)

    # ── Chart description ──────────────────────────────────────────────────
    peak_month  = monthly.loc[monthly["Sales"].idxmax(), "Month_Year"]
    trough_month = monthly.loc[monthly["Sales"].idxmin(), "Month_Year"]
    first_sales  = monthly["Sales"].iloc[0]
    last_sales   = monthly["Sales"].iloc[-1]
    trend_dir    = "upward 📈" if last_sales >= first_sales else "downward 📉"
    avg_monthly  = monthly["Sales"].mean()
    st.info(
        f"📅 **Monthly Trend Insight:** Sales peaked in **{peak_month}** "
        f"(₹{monthly['Sales'].max():,.0f}) and hit their lowest point in **{trough_month}** "
        f"(₹{monthly['Sales'].min():,.0f}). "
        f"The overall trajectory is **{trend_dir}** with an average monthly revenue of "
        f"₹{avg_monthly:,.0f}. "
        f"Profit generally mirrors sales movement, though margins may compress during high-discount periods."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Regional Analysis
# ─────────────────────────────────────────────────────────────────────────────

def plot_regional_analysis(df):
    if df.empty:
        st.warning("No data available for regional analysis.")
        return
    st.subheader("📍 Regional Performance")

    reg = df.groupby("Region").agg({"Sales": "sum", "Profit": "sum"}).reset_index()

    col1, col2 = st.columns(2)
    with col1:
        fig1 = px.bar(reg, x="Region", y="Sales", title="Revenue by Region",
                      labels={"Sales": "Total Revenue"},
                      color="Sales", color_continuous_scale="Blues")
        st.plotly_chart(fig1, use_container_width=True)

        # Description – revenue
        best_r  = reg.loc[reg["Sales"].idxmax(), "Region"]
        worst_r = reg.loc[reg["Sales"].idxmin(), "Region"]
        st.info(
            f"📍 **Regional Revenue:** **{best_r}** leads all regions in total revenue "
            f"(₹{reg['Sales'].max():,.0f}), while **{worst_r}** records the lowest "
            f"(₹{reg['Sales'].min():,.0f}). "
            f"The gap between the top and bottom regions is "
            f"₹{reg['Sales'].max() - reg['Sales'].min():,.0f}, "
            f"suggesting opportunities to develop weaker markets."
        )

    with col2:
        fig2 = px.bar(reg, x="Region", y="Profit", title="Profit by Region",
                      labels={"Profit": "Total Profit"},
                      color="Profit", color_continuous_scale="GnBu")
        st.plotly_chart(fig2, use_container_width=True)

        # Description – profit
        best_rp  = reg.loc[reg["Profit"].idxmax(), "Region"]
        worst_rp = reg.loc[reg["Profit"].idxmin(), "Region"]
        loss_regions = reg[reg["Profit"] < 0]["Region"].tolist()
        loss_note = (f" ⚠️ **{', '.join(loss_regions)}** recorded net losses."
                     if loss_regions else " All regions are profitable.")
        st.info(
            f"💰 **Regional Profitability:** **{best_rp}** is the most profitable region "
            f"(₹{reg['Profit'].max():,.0f}), followed by others.{loss_note}"
        )


# ─────────────────────────────────────────────────────────────────────────────
# Category Analysis
# ─────────────────────────────────────────────────────────────────────────────

def plot_category_analysis(df):
    if df.empty:
        st.warning("No data available for category analysis.")
        return
    st.subheader("📂 Category Analysis")

    cat = df.groupby("Category").agg({"Sales": "sum", "Profit": "sum"}).reset_index()

    fig = px.bar(cat, x="Category", y=["Sales", "Profit"],
                 title="Sales vs Profit by Category", barmode="group",
                 color_discrete_sequence=["royalblue", "steelblue"])
    st.plotly_chart(fig, use_container_width=True)

    # Sub-category sunburst
    sub_cat = df.groupby(["Category", "Sub Category"])["Sales"].sum().reset_index()
    fig_sun = px.sunburst(sub_cat, path=["Category", "Sub Category"], values="Sales",
                          title="Detailed Category Hierarchy")
    st.plotly_chart(fig_sun, use_container_width=True)

    # ── Chart description ──────────────────────────────────────────────────
    top_cat  = cat.loc[cat["Sales"].idxmax(), "Category"]
    top_sub  = sub_cat.loc[sub_cat["Sales"].idxmax(), "Sub Category"]
    top_sub_cat = sub_cat.loc[sub_cat["Sales"].idxmax(), "Category"]
    st.info(
        f"📂 **Category Insights:** **{top_cat}** is the highest-grossing category overall. "
        f"Drilling further, **{top_sub}** (under *{top_sub_cat}*) is the best-performing sub-category "
        f"with ₹{sub_cat['Sales'].max():,.0f} in sales. "
        f"The sunburst chart reveals the nested contribution of each sub-category, "
        f"helping identify which product lines drive the most revenue within each group."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Salesperson Analysis
# ─────────────────────────────────────────────────────────────────────────────

def plot_salesperson_analysis(df):
    if df.empty:
        st.warning("No data available for salesperson analysis.")
        return
    st.subheader("👤 Salesperson Performance")

    sp = df.groupby("Customer Name").agg({"Sales": "sum", "Profit": "sum"}).reset_index()
    top5    = sp.nlargest(5, "Sales")
    bottom5 = sp.nsmallest(5, "Sales")

    col1, col2 = st.columns(2)
    with col1:
        st.write("**Top 5 Performers (Sales)**")
        st.dataframe(top5, hide_index=True)
    with col2:
        st.write("**Bottom 5 Performers (Sales)**")
        st.dataframe(bottom5, hide_index=True)

    fig = px.scatter(sp, x="Sales", y="Profit", hover_name="Customer Name",
                     size="Sales", color="Profit",
                     title="Profit vs Sales per Customer")
    st.plotly_chart(fig, use_container_width=True)

    # ── Chart description ──────────────────────────────────────────────────
    top_person    = top5.iloc[0]["Customer Name"]
    top_sales_val = top5.iloc[0]["Sales"]
    bot_person    = bottom5.iloc[0]["Customer Name"]
    bot_sales_val = bottom5.iloc[0]["Sales"]
    st.info(
        f"👤 **Salesperson Insights:** **{top_person}** leads with ₹{top_sales_val:,.0f} in total sales, "
        f"while **{bot_person}** has the lowest contribution at ₹{bot_sales_val:,.0f}. "
        f"The scatter plot maps each customer's sales against profit — customers in the upper-right "
        f"quadrant are the most valuable, combining high revenue with strong profitability."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Profitability Analysis
# ─────────────────────────────────────────────────────────────────────────────

def plot_profitability_analysis(df):
    if df.empty:
        st.warning("No data available for profitability analysis.")
        return
    st.subheader("📈 Profitability Analysis")

    median_sales  = df["Sales"].median()
    median_profit = df["Profit"].median()
    alert_df      = df[(df["Sales"] > median_sales) & (df["Profit"] < median_profit)]

    col1, col2 = st.columns(2)
    with col1:
        fig = px.box(df, x="Category", y="Profit Margin %",
                     title="Profit Margin Distribution by Category")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.write("**Alert: High Revenue – Low Profit Orders**")
        st.dataframe(alert_df[["Order ID", "Category", "Sales", "Profit"]].head(10),
                     hide_index=True)

    # ── Chart description ──────────────────────────────────────────────────
    overall_avg_margin = df["Profit Margin %"].mean()
    top_margin_cat = (df.groupby("Category")["Profit Margin %"].mean()
                       .idxmax())
    st.info(
        f"📈 **Profitability Summary:** The overall average profit margin is "
        f"**{overall_avg_margin:.1f}%**. "
        f"**{top_margin_cat}** has the healthiest average margin across categories. "
        f"There are **{len(alert_df)}** orders with above-median revenue but below-median profit — "
        f"these are prime candidates for cost review, discount rationalisation, or pricing adjustments."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Discount Impact
# ─────────────────────────────────────────────────────────────────────────────

def plot_discount_impact(df):
    if df.empty:
        st.warning("No data available for discount impact study.")
        return
    st.subheader("🏷️ Discount Impact Study")

    col1, col2 = st.columns(2)
    with col1:
        fig = px.scatter(df, x="Discount", y="Profit", color="Category",
                         size="Sales", hover_data=["Sub Category", "City"],
                         title="Profit vs Discount Intensity",
                         labels={"Discount": "Discount Rate", "Profit": "Profit (INR)"})
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        df_copy = df.copy()
        df_copy["Discount_Bin"] = pd.cut(
            df_copy["Discount"],
            bins=[0, 0.1, 0.2, 0.3, 0.4, 0.5],
            labels=["0–10%", "10–20%", "20–30%", "30–40%", "40%+"],
        )
        fig2 = px.box(df_copy, x="Discount_Bin", y="Profit", color="Discount_Bin",
                      title="Profitability Distribution by Discount Tier",
                      labels={"Discount_Bin": "Discount Bracket"})
        st.plotly_chart(fig2, use_container_width=True)

    # ── Chart description ──────────────────────────────────────────────────
    corr = df["Discount"].corr(df["Profit"])
    corr_word = "strong negative" if corr < -0.4 else ("moderate negative" if corr < -0.1 else "weak/no")
    high_disc  = df[df["Discount"] >= 0.3]
    avg_profit_high = high_disc["Profit"].mean() if not high_disc.empty else 0
    st.info(
        f"🏷️ **Discount Impact:** There is a **{corr_word} correlation** (r = {corr:.2f}) "
        f"between discount rate and profit. "
        f"Orders with discounts ≥ 30% have an average profit of ₹{avg_profit_high:,.0f}, "
        f"suggesting that deep discounts often erode margins significantly. "
        f"The box plot highlights how profit variability increases at higher discount tiers, "
        f"pointing to inconsistent pricing strategy for heavily discounted products."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Correlation Analysis
# ─────────────────────────────────────────────────────────────────────────────

def plot_correlation_analysis(df):
    if df.empty:
        st.warning("No data available for correlation analysis.")
        return
    st.subheader("🔗 Interactive Correlation Analysis")

    corr_cols = ["Sales", "Profit", "Discount", "Profit Margin %"]
    corr_matrix = df[corr_cols].corr()

    fig = px.imshow(corr_matrix, text_auto=True, aspect="auto",
                    color_continuous_scale="Blues",
                    title="Correlation Matrix Heatmap (Interactive)")
    st.plotly_chart(fig, use_container_width=True)

    # ── Chart description ──────────────────────────────────────────────────
    # Find strongest positive & negative pairs (excluding diagonal)
    cm_arr = corr_matrix.to_numpy().copy()
    np.fill_diagonal(cm_arr, np.nan)
    cm = pd.DataFrame(cm_arr, index=corr_matrix.index, columns=corr_matrix.columns)
    stacked = cm.stack()
    strongest_pos = stacked.idxmax()
    strongest_neg = stacked.idxmin()
    st.info(
        f"🔗 **Correlation Insights:** The strongest **positive** correlation is between "
        f"**{strongest_pos[0]}** and **{strongest_pos[1]}** "
        f"(r = {stacked[strongest_pos]:.2f}), meaning they tend to move together. "
        f"The strongest **negative** correlation is between "
        f"**{strongest_neg[0]}** and **{strongest_neg[1]}** "
        f"(r = {stacked[strongest_neg]:.2f}), indicating an inverse relationship. "
        f"These insights can guide where to focus operational improvements."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Performance Ranking
# ─────────────────────────────────────────────────────────────────────────────

def generate_performance_ranking(df):
    st.subheader("🏆 Performance Ranking")

    tab1, tab2, tab3 = st.tabs(["Regions", "Categories", "Salespersons"])

    with tab1:
        r = df.groupby("Region")["Sales"].sum().sort_values(ascending=False).reset_index()
        r["Rank"] = range(1, len(r) + 1)
        st.table(r)

    with tab2:
        r = df.groupby("Category")["Sales"].sum().sort_values(ascending=False).reset_index()
        r["Rank"] = range(1, len(r) + 1)
        st.table(r)

    with tab3:
        r = df.groupby("Customer Name")["Sales"].sum().sort_values(ascending=False).reset_index()
        r["Rank"] = range(1, len(r) + 1)
        st.dataframe(r.head(10))


# ─────────────────────────────────────────────────────────────────────────────
# Reports
# ─────────────────────────────────────────────────────────────────────────────

def show_reports(df, type="Monthly"):
    st.subheader(f"📑 {type} Summary Report")

    if type == "Monthly":
        grp = df.groupby(["Year", "Month"])
        report = grp["Sales"].sum().to_frame("Sales")
        report["Profit"]       = grp["Profit"].sum()
        report["Orders"]       = grp.size()
        report["Avg Discount"] = grp["Discount"].mean()
        report = report.reset_index()

    elif type == "Region-wise":
        grp = df.groupby("Region")
        report = grp["Sales"].sum().to_frame("Sales")
        report["Profit"]       = grp["Profit"].sum()
        report["Orders"]       = grp.size()
        report["Avg Discount"] = grp["Discount"].mean()
        report = report.reset_index()

    elif type == "Executive Summary":
        grp_cat = df.groupby("Category")
        cat_s = grp_cat["Sales"].sum().to_frame("Sales")
        cat_s["Profit"] = grp_cat["Profit"].sum()
        cat_s["Orders"] = grp_cat.size()
        cat_s = cat_s.reset_index()

        grp_reg = df.groupby("Region")
        reg_s = grp_reg["Sales"].sum().to_frame("Sales")
        reg_s["Profit"] = grp_reg["Profit"].sum()
        reg_s["Orders"] = grp_reg.size()
        reg_s = reg_s.reset_index()

        st.write("### 🏆 Category-wise Snapshot")
        st.dataframe(cat_s, use_container_width=True)
        st.write("### 📍 Region-wise Snapshot")
        st.dataframe(reg_s, use_container_width=True)
        report = pd.concat([cat_s.assign(Type="Category"),
                            reg_s.assign(Type="Region")], ignore_index=True)

    else:  # Category-wise
        grp = df.groupby("Category")
        report = grp["Sales"].sum().to_frame("Sales")
        report["Profit"]      = grp["Profit"].sum()
        report["Orders"]      = grp.size()
        report["Avg Margin %"] = grp["Profit Margin %"].mean()
        report = report.reset_index()

    st.dataframe(report, use_container_width=True)
    st.download_button("📥 Download CSV", report.to_csv(index=False),
                       f"{type}_report.csv", "text/csv")


# ─────────────────────────────────────────────────────────────────────────────
# Own Analysis  –  Upload & explore any dataset
# ─────────────────────────────────────────────────────────────────────────────

def show_own_analysis():
    st.title("🔬 Own Analysis – Bring Your Own Dataset")
    st.markdown(
        "Upload **any CSV, Excel, or JSON file** and get instant "
        "visualisations, statistics, and correlation analysis powered by Pandas & Plotly."
    )
    st.divider()

    # ── File upload ───────────────────────────────────────────────────────────
    uploaded = st.file_uploader(
        "📂 Upload your dataset",
        type=["csv", "xlsx", "xls", "json"],
        help="Supported formats: CSV, Excel (.xlsx / .xls), JSON",
    )

    if uploaded is None:
        st.info(
            "👆 Upload a file above to begin. "
            "Your data stays private and is never saved to disk."
        )
        _show_sample_format()
        return

    # ── Load ──────────────────────────────────────────────────────────────────
    df, err = _load_user_file(uploaded)
    if err:
        st.error(f"❌ Could not read file: {err}")
        return

    st.success(f"✅ Loaded **{uploaded.name}** — {df.shape[0]:,} rows × {df.shape[1]} columns")

    # ── Column type detection ─────────────────────────────────────────────────
    num_cols  = df.select_dtypes(include=np.number).columns.tolist()
    cat_cols  = df.select_dtypes(include=["object", "category"]).columns.tolist()
    date_cols = _detect_date_cols(df, cat_cols)
    # remove detected date cols from cat_cols display list
    cat_only  = [c for c in cat_cols if c not in date_cols]

    # ── Tabs ──────────────────────────────────────────────────────────────────
    t1, t2, t3, t4, t5, t6 = st.tabs([
        "🗂 Data Preview",
        "📊 Summary Stats",
        "📈 Distribution",
        "🔗 Correlation",
        "📉 Custom Chart",
        "📑 Export Report",
    ])

    # ── Tab 1: Data Preview ───────────────────────────────────────────────────
    with t1:
        st.subheader("Data Preview")
        col_l, col_r = st.columns([3, 1])
        with col_l:
            n_rows = st.slider("Rows to display", 5, min(500, len(df)), 20, key="oa_rows")
        with col_r:
            show_tail = st.checkbox("Show tail instead", key="oa_tail")

        st.dataframe(df.tail(n_rows) if show_tail else df.head(n_rows), use_container_width=True)

        st.markdown("**Column types detected**")
        type_df = pd.DataFrame({
            "Column": df.columns,
            "Dtype":  df.dtypes.astype(str).values,
            "Non-null": df.notnull().sum().values,
            "Null %":  (df.isnull().mean() * 100).round(2).values,
            "Unique":  df.nunique().values,
        })
        st.dataframe(type_df, use_container_width=True, hide_index=True)

    # ── Tab 2: Summary Stats ──────────────────────────────────────────────────
    with t2:
        st.subheader("Summary Statistics")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rows",       f"{df.shape[0]:,}")
        c2.metric("Columns",    df.shape[1])
        c3.metric("Missing cells", f"{df.isnull().sum().sum():,}")
        c4.metric("Duplicate rows", f"{df.duplicated().sum():,}")

        st.divider()

        if num_cols:
            st.markdown("#### 🔢 Numeric Summary")
            st.dataframe(df[num_cols].describe().T.round(3), use_container_width=True)
        else:
            st.info("No numeric columns found.")

        if cat_only:
            st.markdown("#### 🔤 Categorical Summary")
            rows = []
            for col in cat_only:
                vc = df[col].value_counts()
                rows.append({
                    "Column":    col,
                    "Unique":    df[col].nunique(),
                    "Top value": vc.index[0] if len(vc) else "—",
                    "Top freq":  int(vc.iloc[0]) if len(vc) else 0,
                    "Top %":     f"{vc.iloc[0]/len(df)*100:.1f}%" if len(vc) else "—",
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        if date_cols:
            st.markdown("#### 📅 Date Columns")
            for dc in date_cols:
                try:
                    parsed = pd.to_datetime(df[dc], infer_datetime_format=True, errors="coerce")
                    st.write(f"**{dc}** — min: `{parsed.min()}` | max: `{parsed.max()}` | nulls: `{parsed.isnull().sum()}`")
                except Exception:
                    pass

    # ── Tab 3: Distribution ───────────────────────────────────────────────────
    with t3:
        st.subheader("Distribution Explorer")
        if not num_cols and not cat_only:
            st.warning("No plottable columns found.")
        else:
            col_choice = st.selectbox("Select column", num_cols + cat_only, key="oa_dist_col")

            if col_choice in num_cols:
                sub1, sub2 = st.columns(2)
                with sub1:
                    bins = st.slider("Histogram bins", 5, 100, 30, key="oa_bins")
                    fig_hist = px.histogram(
                        df, x=col_choice, nbins=bins,
                        title=f"Histogram – {col_choice}",
                        color_discrete_sequence=["royalblue"],
                        template="plotly_white",
                    )
                    st.plotly_chart(fig_hist, use_container_width=True)

                with sub2:
                    fig_box = px.box(
                        df, y=col_choice,
                        title=f"Box Plot – {col_choice}",
                        color_discrete_sequence=["steelblue"],
                        template="plotly_white",
                    )
                    st.plotly_chart(fig_box, use_container_width=True)

                # Skewness / kurtosis
                skew = df[col_choice].skew()
                kurt = df[col_choice].kurt()
                st.info(
                    f"**{col_choice}**: mean = {df[col_choice].mean():.3f}, "
                    f"median = {df[col_choice].median():.3f}, "
                    f"std = {df[col_choice].std():.3f}, "
                    f"skewness = {skew:.3f}, kurtosis = {kurt:.3f}"
                )
            else:
                top_n = st.slider("Top N categories", 5, 30, 10, key="oa_topn")
                vc = df[col_choice].value_counts().head(top_n).reset_index()
                vc.columns = [col_choice, "Count"]
                fig_bar = px.bar(
                    vc, x=col_choice, y="Count",
                    title=f"Top {top_n} values – {col_choice}",
                    color="Count", color_continuous_scale="Blues",
                    template="plotly_white",
                )
                st.plotly_chart(fig_bar, use_container_width=True)

                fig_pie = px.pie(
                    vc, names=col_choice, values="Count",
                    title=f"Proportion – {col_choice}",
                    color_discrete_sequence=px.colors.qualitative.Pastel,
                )
                st.plotly_chart(fig_pie, use_container_width=True)

    # ── Tab 4: Correlation ────────────────────────────────────────────────────
    with t4:
        st.subheader("Correlation Analysis")
        if len(num_cols) < 2:
            st.warning("Need at least 2 numeric columns for correlation analysis.")
        else:
            selected_corr = st.multiselect(
                "Select numeric columns", num_cols, default=num_cols[:min(8, len(num_cols))],
                key="oa_corr_cols"
            )
            if len(selected_corr) >= 2:
                corr_method = st.radio("Method", ["pearson", "spearman", "kendall"],
                                       horizontal=True, key="oa_corr_method")
                corr_mat = df[selected_corr].corr(method=corr_method)

                fig_heat = px.imshow(
                    corr_mat, text_auto=".2f", aspect="auto",
                    color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                    title=f"Correlation Heatmap ({corr_method.title()})",
                )
                st.plotly_chart(fig_heat, use_container_width=True)

                # Strongest pairs
                cm2 = corr_mat.to_numpy().copy()
                np.fill_diagonal(cm2, np.nan)
                cm2 = pd.DataFrame(cm2, index=corr_mat.index, columns=corr_mat.columns)
                stacked = cm2.stack().dropna()
                if len(stacked):
                    pos_pair = stacked.idxmax()
                    neg_pair = stacked.idxmin()
                    st.info(
                        f"Strongest **positive** pair: **{pos_pair[0]}** ↔ **{pos_pair[1]}** "
                        f"(r = {stacked[pos_pair]:.3f})  |  "
                        f"Strongest **negative** pair: **{neg_pair[0]}** ↔ **{neg_pair[1]}** "
                        f"(r = {stacked[neg_pair]:.3f})"
                    )

                # Scatter for chosen pair
                st.markdown("#### Scatter Plot")
                sa, sb = st.columns(2)
                x_col = sa.selectbox("X axis", selected_corr, index=0, key="oa_sx")
                y_col = sb.selectbox("Y axis", selected_corr, index=1, key="oa_sy")
                color_col = st.selectbox("Color by (optional)", ["None"] + cat_only, key="oa_sc")
                fig_sc = px.scatter(
                    df, x=x_col, y=y_col,
                    color=None if color_col == "None" else color_col,
                    trendline="ols",
                    title=f"{x_col} vs {y_col}",
                    template="plotly_white",
                    opacity=0.7,
                )
                st.plotly_chart(fig_sc, use_container_width=True)
            else:
                st.info("Select at least 2 columns.")

    # ── Tab 5: Custom Chart ───────────────────────────────────────────────────
    with t5:
        st.subheader("Custom Chart Builder")

        chart_type = st.selectbox(
            "Chart type",
            ["Bar", "Line", "Scatter", "Area", "Pie / Donut", "Box", "Violin", "Histogram", "Heatmap (pivot)"],
            key="oa_chart_type"
        )

        all_cols = df.columns.tolist()

        if chart_type in ["Bar", "Line", "Area", "Scatter"]:
            cx, cy, ccolor = st.columns(3)
            x_c  = cx.selectbox("X axis",    all_cols, key="oa_cx")
            y_c  = cy.selectbox("Y axis",    num_cols if num_cols else all_cols, key="oa_cy")
            col_c = ccolor.selectbox("Color by", ["None"] + cat_only, key="oa_cc")
            color_arg = None if col_c == "None" else col_c

            agg = st.radio("Aggregate Y by X?", ["None (raw)", "Sum", "Mean", "Count"],
                           horizontal=True, key="oa_agg")
            plot_df = df.copy()
            if agg != "None (raw)":
                agg_fn = {"Sum": "sum", "Mean": "mean", "Count": "count"}[agg]
                if color_arg:
                    plot_df = df.groupby([x_c, color_arg])[y_c].agg(agg_fn).reset_index()
                else:
                    plot_df = df.groupby(x_c)[y_c].agg(agg_fn).reset_index()

            fn_map = {"Bar": px.bar, "Line": px.line, "Area": px.area, "Scatter": px.scatter}
            fig = fn_map[chart_type](
                plot_df, x=x_c, y=y_c, color=color_arg,
                title=f"{chart_type} – {y_c} by {x_c}",
                template="plotly_white",
            )
            st.plotly_chart(fig, use_container_width=True)

        elif chart_type == "Pie / Donut":
            pn, pv = st.columns(2)
            names_c  = pn.selectbox("Names",  cat_only if cat_only else all_cols, key="oa_pnames")
            values_c = pv.selectbox("Values", num_cols if num_cols else all_cols,  key="oa_pvals")
            hole = st.slider("Hole size (0 = pie, >0 = donut)", 0.0, 0.8, 0.0, 0.05, key="oa_hole")
            top_k = st.slider("Top N slices", 3, 30, 10, key="oa_topk")
            agg_pie = df.groupby(names_c)[values_c].sum().nlargest(top_k).reset_index()
            fig = px.pie(agg_pie, names=names_c, values=values_c, hole=hole,
                         title=f"Top {top_k} – {values_c} by {names_c}",
                         color_discrete_sequence=px.colors.qualitative.Pastel)
            st.plotly_chart(fig, use_container_width=True)

        elif chart_type in ["Box", "Violin"]:
            bx, by, bc = st.columns(3)
            x_c   = bx.selectbox("X (category)", ["None"] + cat_only, key="oa_bx")
            y_c   = by.selectbox("Y (numeric)",  num_cols if num_cols else all_cols, key="oa_by")
            col_c = bc.selectbox("Color by",     ["None"] + cat_only, key="oa_bcc")
            fn = px.box if chart_type == "Box" else px.violin
            fig = fn(
                df,
                x=None if x_c == "None" else x_c,
                y=y_c,
                color=None if col_c == "None" else col_c,
                title=f"{chart_type} – {y_c}",
                template="plotly_white",
            )
            st.plotly_chart(fig, use_container_width=True)

        elif chart_type == "Histogram":
            hc, hb = st.columns(2)
            h_col  = hc.selectbox("Column", num_cols if num_cols else all_cols, key="oa_hc")
            h_bins = hb.slider("Bins", 5, 150, 30, key="oa_hbins")
            col_c  = st.selectbox("Color by", ["None"] + cat_only, key="oa_hcol")
            fig = px.histogram(
                df, x=h_col, nbins=h_bins,
                color=None if col_c == "None" else col_c,
                title=f"Histogram – {h_col}",
                template="plotly_white",
                barmode="overlay",
            )
            st.plotly_chart(fig, use_container_width=True)

        elif chart_type == "Heatmap (pivot)":
            if len(cat_only) < 2 or not num_cols:
                st.warning("Need at least 2 categorical columns and 1 numeric column.")
            else:
                pr, pc, pv = st.columns(3)
                row_c = pr.selectbox("Rows",   cat_only,                   key="oa_hr")
                col_c = pc.selectbox("Columns", [c for c in cat_only if c != row_c], key="oa_hc2")
                val_c = pv.selectbox("Values",  num_cols,                  key="oa_hv")
                agg_m = st.radio("Aggregate", ["mean", "sum", "count"], horizontal=True, key="oa_hagg")
                pivot = df.pivot_table(index=row_c, columns=col_c, values=val_c, aggfunc=agg_m)
                fig = px.imshow(
                    pivot, text_auto=".1f", aspect="auto",
                    color_continuous_scale="Blues",
                    title=f"Pivot Heatmap – {agg_m}({val_c})",
                )
                st.plotly_chart(fig, use_container_width=True)

    # ── Tab 6: Export Report ──────────────────────────────────────────────────
    with t6:
        st.subheader("Export Report")
        st.markdown("Download cleaned data or summary statistics.")

        r1, r2 = st.columns(2)
        with r1:
            csv_bytes = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 Download full data as CSV",
                csv_bytes,
                f"{uploaded.name.rsplit('.', 1)[0]}_cleaned.csv",
                "text/csv",
                use_container_width=True,
            )
        with r2:
            if num_cols:
                desc_bytes = df[num_cols].describe().T.round(4).to_csv().encode("utf-8")
                st.download_button(
                    "📥 Download numeric summary CSV",
                    desc_bytes,
                    f"{uploaded.name.rsplit('.', 1)[0]}_summary.csv",
                    "text/csv",
                    use_container_width=True,
                )

        if num_cols:
            st.markdown("#### Numeric Summary (preview)")
            st.dataframe(df[num_cols].describe().T.round(3), use_container_width=True)

        if cat_only:
            st.markdown("#### Categorical Value Counts")
            chosen_cat = st.selectbox("Column", cat_only, key="oa_vc_col")
            st.dataframe(
                df[chosen_cat].value_counts().rename_axis(chosen_cat).reset_index(name="Count"),
                use_container_width=True, hide_index=True
            )


# ── Internal helpers ──────────────────────────────────────────────────────────

def _load_user_file(uploaded_file):
    name = uploaded_file.name.lower()
    try:
        if name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        elif name.endswith((".xlsx", ".xls")):
            df = pd.read_excel(uploaded_file)
        elif name.endswith(".json"):
            df = pd.read_json(uploaded_file)
        else:
            return None, "Unsupported format. Upload CSV, Excel, or JSON."
        return df, None
    except Exception as e:
        return None, str(e)


def _detect_date_cols(df, cat_cols):
    date_cols = []
    for col in cat_cols:
        sample = df[col].dropna().head(50)
        try:
            pd.to_datetime(sample, infer_datetime_format=True)
            date_cols.append(col)
        except Exception:
            pass
    return date_cols


def _show_sample_format():
    st.markdown("#### 📋 Expected format example")
    sample = pd.DataFrame({
        "Date":     ["2024-01-01", "2024-01-02"],
        "Category": ["Electronics", "Clothing"],
        "Sales":    [15000, 8500],
        "Profit":   [3200, 1700],
        "Region":   ["North", "South"],
    })
    st.dataframe(sample, use_container_width=True, hide_index=True)
    st.caption("Any CSV / Excel / JSON with numeric & categorical columns works.")