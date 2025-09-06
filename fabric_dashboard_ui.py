# fabric_dashboard_ui.py

import pandas as pd
import plotly.express as px
import dash_bootstrap_components as dbc
from dash import Dash, dcc, html, dash_table, Input, Output
import re

# =======================
# CONSTANTS + DATA LOADING
# =======================
FILE_PATH = "Book1.xlsx"
SHEET_NAME = "Sheet1"

def load_latest_df():
    df = pd.read_excel(FILE_PATH, sheet_name=SHEET_NAME, header=2)
    df.columns = [str(c).strip() for c in df.columns]

    # Parse Rec.Date correctly
    df["Rec.Date_dt"] = pd.to_datetime(df["Rec.Date"], errors="coerce", dayfirst=True)
    df["Rec.Date"] = df["Rec.Date_dt"].dt.strftime("%d-%m-%y")

    # Extract design prefix (AA, SK, HA)
    if "Design" in df.columns:
        df["DesignPrefix"] = df["Design"].astype(str).str.extract(r"([A-Za-z]+)")
    else:
        df["DesignPrefix"] = None

    return df

# =======================
# KPI CARDS
# =======================
def make_kpi_cards(df):
    total_receipt = df["Receipt Meters"].sum()
    total_produced = df["Produced"].sum()
    total_balance = df["Balance"].sum()

    return dbc.Row([
        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H5("Total Receipt", className="card-title"),
                html.H2(f"{total_receipt:,.0f} mtr")
            ])
        ], color="primary", inverse=True), width=4),

        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H5("Total Produced", className="card-title"),
                html.H2(f"{total_produced:,.0f} mtr")
            ])
        ], color="success", inverse=True), width=4),

        dbc.Col(dbc.Card([
            dbc.CardBody([
                html.H5("Balance", className="card-title"),
                html.H2(f"{total_balance:,.0f} mtr")
            ])
        ], color="warning", inverse=True), width=4),
    ], className="mb-4")

# =======================
# APP INIT
# =======================
app = Dash(
    __name__,
    external_stylesheets=[dbc.themes.DARKLY],
    suppress_callback_exceptions=True
)

# =======================
# SIDEBAR
# =======================
sidebar = html.Div(
    [
        html.H2("📊 Dashboard", className="display-6"),
        html.Hr(),
        dbc.Nav(
            [
                dbc.NavLink("Overview", href="/", active="exact"),
                dbc.NavLink("Charts", href="/charts", active="exact"),
                dbc.NavLink("Data Table", href="/table", active="exact"),
                dbc.NavLink("Analysis", href="/analysis", active="exact"),
                dbc.NavLink("Design Analysis", href="/design-analysis", active="exact"),
            ],
            vertical=True,
            pills=True,
        ),
        html.Hr(),
    ],
    style={
        "position": "fixed",
        "top": 0,
        "left": 0,
        "bottom": 0,
        "width": "16rem",
        "padding": "2rem 1rem",
        "backgroundColor": "#111111",
        "color": "white",
    },
)

# =======================
# CONTENT AREA
# =======================
content = html.Div(id="page-content", style={"marginLeft": "18rem", "padding": "2rem"})
app.layout = html.Div([dcc.Location(id="url"), sidebar, content])

# =======================
# CALLBACKS
# =======================
@app.callback(
    Output("page-content", "children"),
    [Input("url", "pathname")]
)
def render_page(pathname):
    df = load_latest_df()

    # ================== Overview Page ==================
    if pathname == "/":
        customer_summary = df.groupby("Customer").agg({
            "Receipt Meters": "sum",
            "Produced": "sum",
            "Balance": "sum"
        }).reset_index()
        customer_summary["Efficiency %"] = (
            (customer_summary["Produced"] / customer_summary["Receipt Meters"]) * 100
        ).round(1)

        return html.Div([
            html.H3("Overview"),
            make_kpi_cards(df),
            html.H4("Customer-Wise Summary"),
            dash_table.DataTable(
                columns=[{"name": i, "id": i} for i in customer_summary.columns],
                data=customer_summary.to_dict("records"),
                style_table={"overflowX": "auto"},
                style_cell={"textAlign": "left", "padding": "8px"},
                style_header={"backgroundColor": "#1f2c56", "color": "white", "fontWeight": "bold"},
                style_data={"backgroundColor": "#111111", "color": "white"},
            )
        ])

    # ================== Charts Page ==================
    elif pathname == "/charts":
        return html.Div([
            html.H3("Charts"),
            make_kpi_cards(df),
            dbc.Row([
                dbc.Col(dcc.Dropdown(
                    id="customer-filter",
                    options=[{"label": c, "value": c} for c in df["Customer"].dropna().unique()],
                    multi=True,
                    placeholder="Filter by Customer",
                    style={"color": "black", "backgroundColor": "white"}
                ), width=6),
                dbc.Col(dcc.Dropdown(
                    id="fabric-filter",
                    options=[{"label": f, "value": f} for f in df["Fabric"].dropna().unique()],
                    multi=True,
                    placeholder="Filter by Fabric",
                    style={"color": "black", "backgroundColor": "white"}
                ), width=6),
            ], className="mb-4"),
            dbc.Row([dbc.Col(dcc.Graph(id="customer-bar"), width=6),
                     dbc.Col(dcc.Graph(id="fabric-balance-bar"), width=6)], className="mb-4"),
            dbc.Row([dbc.Col(dcc.Graph(id="fabric-pie"), width=12)]),
        ])

    # ================== Data Table Page ==================
    elif pathname == "/table":
        display_df = df.drop(columns=["Rec.Date_dt"], errors="ignore")
        return html.Div([
            html.H3("Detailed Data", className="mb-4"),
            dash_table.DataTable(
                id="data-table",
                columns=[{"name": i, "id": i} for i in display_df.columns],
                data=display_df.to_dict("records"),
                page_size=12,
                style_table={"overflowX": "auto", "maxHeight": "500px", "overflowY": "auto"},
                style_cell={"textAlign": "left", "padding": "8px"},
                style_header={"backgroundColor": "#1f2c56", "color": "white", "fontWeight": "bold"},
                style_data={"backgroundColor": "#111111", "color": "white"},
            )
        ])

    # ================== Analysis Page ==================
    elif pathname == "/analysis":
        df_chart = df.copy()
        df_chart["Rec.Date_str"] = df_chart["Rec.Date_dt"].dt.strftime("%d-%m-%y")

        return html.Div([
            html.H3("Advanced Analysis", className="mb-4"),
            make_kpi_cards(df),

            dbc.Row([
                dbc.Col(dcc.Graph(
                    figure=px.line(
                        df_chart.groupby("Rec.Date_str")[["Produced"]].sum().reset_index(),
                        x="Rec.Date_str", y="Produced", title="Production Trend Over Time"
                    )
                ), width=6),
                dbc.Col(dcc.Graph(
                    figure=px.area(
                        df_chart.groupby("Rec.Date_str")[["Receipt Meters"]].sum().reset_index(),
                        x="Rec.Date_str", y="Receipt Meters", title="Receipts Over Time"
                    )
                ), width=6),
            ], className="mb-4"),

            dbc.Row([
                dbc.Col(dcc.Graph(
                    figure=px.histogram(df, x="Produced", nbins=20, title="Distribution of Production Quantities")
                ), width=6),
                dbc.Col(dcc.Graph(
                    figure=px.scatter(df, x="Receipt Meters", y="Produced", color="Customer",
                                      title="Produced vs Receipt by Customer")
                ), width=6),
            ])
        ])

    # ================== Design Analysis Page ==================
    elif pathname == "/design-analysis":
        return html.Div([
            html.H3("Design Analysis", className="mb-4"),

            dcc.Dropdown(
                id="period-filter",
                options=[
                    {"label": "Last 3 Months", "value": "3M"},
                    {"label": "Last 6 Months", "value": "6M"},
                    {"label": "Last 1 Year", "value": "1Y"},
                    {"label": "All Time", "value": "ALL"},
                ],
                value="ALL",
                style={"color": "black", "backgroundColor": "white"},
                className="mb-4"
            ),

            dbc.Row([
                dbc.Col(dcc.Graph(id="design-bar"), width=12)
            ], className="mb-4"),

            html.H4("Design Summary Table"),
            dash_table.DataTable(id="design-summary",
                style_table={"overflowX": "auto"},
                style_cell={"textAlign": "left", "padding": "8px"},
                style_header={"backgroundColor": "#1f2c56", "color": "white", "fontWeight": "bold"},
                style_data={"backgroundColor": "#111111", "color": "white"},
            ),

            html.H3("Design Prefix Performance", className="mt-5"),
            dbc.Row([
                dbc.Col(dcc.Graph(id="prefix-pie"), width=6),
                dbc.Col(dcc.Graph(id="prefix-bar"), width=6),
            ], className="mb-4"),

            html.H4("Design Prefix Summary Table"),
            dash_table.DataTable(id="prefix-summary",
                style_table={"overflowX": "auto"},
                style_cell={"textAlign": "left", "padding": "8px"},
                style_header={"backgroundColor": "#1f2c56", "color": "white", "fontWeight": "bold"},
                style_data={"backgroundColor": "#111111", "color": "white"},
            ),

            html.Button("Download CSV", id="download-btn", n_clicks=0, className="btn btn-primary mt-3"),
            dcc.Download(id="download-dataframe-csv"),
        ])

    return html.Div([html.H3("404 - Page Not Found")])

# ================== Charts update ==================
@app.callback(
    [Output("customer-bar", "figure"),
     Output("fabric-balance-bar", "figure"),
     Output("fabric-pie", "figure")],
    [Input("customer-filter", "value"),
     Input("fabric-filter", "value")]
)
def update_charts(customers, fabrics):
    df = load_latest_df()
    if customers:
        df = df[df["Customer"].isin(customers)]
    if fabrics:
        df = df[df["Fabric"].isin(fabrics)]

    cust_fig = px.bar(
        df.groupby("Customer")[["Receipt Meters", "Produced"]].sum().reset_index(),
        x="Customer", y=["Receipt Meters", "Produced"],
        barmode="group", title="Produced vs Receipt by Customer"
    )
    fabric_fig = px.bar(
        df.groupby("Fabric")["Balance"].sum().reset_index(),
        x="Fabric", y="Balance", title="Balance by Fabric"
    )
    pie_fig = px.pie(
        df.groupby("Fabric")["Receipt Meters"].sum().reset_index(),
        values="Receipt Meters", names="Fabric", title="Fabric-wise Share of Receipts"
    )
    return cust_fig, fabric_fig, pie_fig

# ================== Design Analysis update ==================
@app.callback(
    [Output("design-bar", "figure"),
     Output("design-summary", "data"),
     Output("design-summary", "columns"),
     Output("prefix-pie", "figure"),
     Output("prefix-bar", "figure"),
     Output("prefix-summary", "data"),
     Output("prefix-summary", "columns")],
    [Input("period-filter", "value")]
)
def update_design_analysis(period):
    df = load_latest_df()
    if period != "ALL":
        cutoff = None
        if period == "3M":
            cutoff = pd.Timestamp.today() - pd.DateOffset(months=3)
        elif period == "6M":
            cutoff = pd.Timestamp.today() - pd.DateOffset(months=6)
        elif period == "1Y":
            cutoff = pd.Timestamp.today() - pd.DateOffset(years=1)
        if cutoff is not None:
            df = df[df["Rec.Date_dt"] >= cutoff]

    # Full design summary
    design_summary = df.groupby("Design")[["Produced"]].sum().reset_index()
    design_bar = px.bar(design_summary, x="Design", y="Produced", title="Production by Design")
    design_bar.update_xaxes(tickangle=-45)

    # Table data for full design
    design_summary_data = design_summary.to_dict("records")
    design_summary_columns = [{"name": i, "id": i} for i in design_summary.columns]

    # Prefix summary
    prefix_summary = df.groupby("DesignPrefix")[["Receipt Meters", "Produced"]].sum().reset_index()
    prefix_summary["Efficiency %"] = ((prefix_summary["Produced"] / prefix_summary["Receipt Meters"]) * 100).round(1)
    total_prod = prefix_summary["Produced"].sum()
    prefix_summary["% of Total"] = ((prefix_summary["Produced"] / total_prod) * 100).round(1)

    # Pie chart
    prefix_pie = px.pie(prefix_summary, values="Produced", names="DesignPrefix", title="Production Share by Prefix", hole=0.4)
    prefix_pie.update_traces(textinfo="label+percent")
    prefix_pie.update_layout(legend=dict(yanchor="top", y=1, xanchor="left", x=1))

    # Bar chart
    prefix_bar = px.bar(prefix_summary, x="DesignPrefix", y="Produced", text="Produced", title="Production by Prefix")
    prefix_bar.update_traces(texttemplate='%{text:.0f}', textposition="outside")

    # Table data
    prefix_summary_data = prefix_summary.to_dict("records")
    prefix_summary_columns = [{"name": i, "id": i} for i in prefix_summary.columns]

    return design_bar, design_summary_data, design_summary_columns, prefix_pie, prefix_bar, prefix_summary_data, prefix_summary_columns

# ================== Download callback ==================
@app.callback(
    Output("download-dataframe-csv", "data"),
    [Input("download-btn", "n_clicks")],
    prevent_initial_call=True
)
def download_prefix_summary(n_clicks):
    df = load_latest_df()
    prefix_summary = df.groupby("DesignPrefix")[["Receipt Meters", "Produced"]].sum().reset_index()
    prefix_summary["Efficiency %"] = ((prefix_summary["Produced"] / prefix_summary["Receipt Meters"]) * 100).round(1)
    total_prod = prefix_summary["Produced"].sum()
    prefix_summary["% of Total"] = ((prefix_summary["Produced"] / total_prod) * 100).round(1)

    return dcc.send_data_frame(prefix_summary.to_csv, "prefix_summary.csv", index=False)

# =======================
# RUN APP
# =======================
if __name__ == "__main__":
    app.run_server(debug=True)
