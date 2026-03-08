import io
import os
import sqlite3
from datetime import datetime

import pandas as pd
from flask import Flask, Response, jsonify, render_template, send_file
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
DB_PATH = os.path.join(INSTANCE_DIR, "app.db")

FIRST_XLSX = os.path.join(DATA_DIR, "First-seo_research_lab_dashboard_v2.xlsx")
SECOND_XLSX = os.path.join(DATA_DIR, "Second-seo_research_lab_architecture.xlsx")
THIRD_XLSX = os.path.join(DATA_DIR, "Third-seo_research_lab_input_with_weekly_report.xlsx")

APP_NAME = "Gia Research Lab BI App"
REPORT_NAME = "Gia Research Lab Report"

app = Flask(__name__, instance_path=INSTANCE_DIR)
os.makedirs(INSTANCE_DIR, exist_ok=True)


def safe_read_excel(path, sheet_name, **kwargs):
    try:
        return pd.read_excel(path, sheet_name=sheet_name, **kwargs)
    except Exception:
        return pd.DataFrame()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS app_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_name TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()


def log_event(name):
    conn = get_db()
    conn.execute(
        "INSERT INTO app_log (event_name, created_at) VALUES (?, ?)",
        (name, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()


def load_first_metrics():
    traffic = safe_read_excel(FIRST_XLSX, "Inputs_Traffic")
    conv = safe_read_excel(FIRST_XLSX, "Inputs_Conversions")
    rev = safe_read_excel(FIRST_XLSX, "Inputs_Revenue")

    traffic_total = int(pd.to_numeric(traffic.get("SEO流入", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()) if not traffic.empty else 0
    lp_total = int(pd.to_numeric(traffic.get("LP訪問", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()) if not traffic.empty else 0
    cta_total = int(pd.to_numeric(conv.get("CTAクリック", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()) if not conv.empty else 0
    cv_total = int(pd.to_numeric(conv.get("CV", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()) if not conv.empty else 0
    revenue_total = float(pd.to_numeric(rev.get("売上", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()) if not rev.empty else 0
    cost_total = float(pd.to_numeric(rev.get("コスト", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()) if not rev.empty else 0

    return {
        "seo_traffic": traffic_total,
        "lp_visits": lp_total,
        "cta_clicks": cta_total,
        "conversions": cv_total,
        "cta_rate": (cta_total / lp_total) if lp_total else 0,
        "cvr": (cv_total / lp_total) if lp_total else 0,
        "revenue": revenue_total,
        "cost": cost_total,
        "profit": revenue_total - cost_total,
    }


def load_third_metrics():
    sc = safe_read_excel(THIRD_XLSX, "Inputs_SC_Daily")
    articles = safe_read_excel(THIRD_XLSX, "Inputs_Articles")
    tasks = safe_read_excel(THIRD_XLSX, "Inputs_Tasks")
    weekly = safe_read_excel(THIRD_XLSX, "Weekly_Report")

    impressions = int(pd.to_numeric(sc.get("Impressions", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()) if not sc.empty else 0
    clicks = int(pd.to_numeric(sc.get("Clicks", pd.Series(dtype=float)), errors="coerce").fillna(0).sum()) if not sc.empty else 0
    positions = pd.to_numeric(sc.get("Position", pd.Series(dtype=float)), errors="coerce").dropna() if not sc.empty else pd.Series(dtype=float)
    avg_position = float(positions.mean()) if len(positions) else 0.0

    published = 0
    drafts = 0
    if not articles.empty and "ステータス" in articles.columns:
        published = int((articles["ステータス"] == "公開").sum())
        drafts = int((articles["ステータス"] == "下書き").sum())

    task_done = 0
    task_open = 0
    if not tasks.empty and "ステータス" in tasks.columns:
        task_done = int((tasks["ステータス"] == "完了").sum())
        task_open = int((tasks["ステータス"] != "完了").sum())

    weekly_rows = weekly.fillna("").to_dict(orient="records") if not weekly.empty else []

    return {
        "impressions": impressions,
        "clicks": clicks,
        "ctr": (clicks / impressions) if impressions else 0,
        "avg_position": avg_position,
        "published_articles": published,
        "draft_articles": drafts,
        "task_done": task_done,
        "task_open": task_open,
        "weekly_rows": weekly_rows,
        "sc_df": sc.fillna("") if not sc.empty else pd.DataFrame(),
        "articles_df": articles.fillna("") if not articles.empty else pd.DataFrame(),
        "tasks_df": tasks.fillna("") if not tasks.empty else pd.DataFrame(),
    }


def load_architecture():
    layers = safe_read_excel(SECOND_XLSX, "Architecture_Layers")
    tech = safe_read_excel(SECOND_XLSX, "Tech_Stack")
    flow = safe_read_excel(SECOND_XLSX, "Data_Flow")
    amap = safe_read_excel(SECOND_XLSX, "Architecture_Map", header=None)
    arch_text = ""
    if not amap.empty:
        vals = amap.fillna("").astype(str).values.flatten().tolist()
        arch_text = "\n".join([v for v in vals if v.strip()])
    return {
        "layers": layers.fillna("").to_dict(orient="records") if not layers.empty else [],
        "tech": tech.fillna("").to_dict(orient="records") if not tech.empty else [],
        "flow": flow.fillna("").to_dict(orient="records") if not flow.empty else [],
        "arch_text": arch_text,
    }


@app.before_request
def _setup():
    init_db()


@app.route("/")
def dashboard():
    log_event("dashboard_view")
    kpi1 = load_first_metrics()
    kpi2 = load_third_metrics()
    arch = load_architecture()

    cards = [
        ("SEO流入", kpi1["seo_traffic"]),
        ("LP訪問", kpi1["lp_visits"]),
        ("CTAクリック", kpi1["cta_clicks"]),
        ("CV", kpi1["conversions"]),
        ("CTA率", f'{kpi1["cta_rate"]:.1%}'),
        ("CVR", f'{kpi1["cvr"]:.1%}'),
        ("売上", f'{kpi1["revenue"]:,.0f}'),
        ("コスト", f'{kpi1["cost"]:,.0f}'),
        ("利益", f'{kpi1["profit"]:,.0f}'),
        ("Impressions", kpi2["impressions"]),
        ("Clicks", kpi2["clicks"]),
        ("Search CTR", f'{kpi2["ctr"]:.1%}'),
        ("平均順位", f'{kpi2["avg_position"]:.1f}'),
        ("公開記事", kpi2["published_articles"]),
        ("下書き記事", kpi2["draft_articles"]),
        ("完了タスク", kpi2["task_done"]),
    ]

    recent_sc = kpi2["sc_df"].tail(10).to_dict(orient="records") if not kpi2["sc_df"].empty else []
    recent_articles = kpi2["articles_df"].head(10).to_dict(orient="records") if not kpi2["articles_df"].empty else []

    return render_template(
        "dashboard.html",
        app_name=APP_NAME,
        cards=cards,
        kpi1=kpi1,
        kpi2=kpi2,
        recent_sc=recent_sc,
        recent_articles=recent_articles,
        architecture=arch,
    )


@app.route("/api/summary")
def api_summary():
    return jsonify({
        "app_name": APP_NAME,
        "funnel": load_first_metrics(),
        "seo": {
            k: v for k, v in load_third_metrics().items()
            if k in ["impressions", "clicks", "ctr", "avg_position", "published_articles", "draft_articles", "task_done", "task_open"]
        }
    })


@app.route("/export/summary.csv")
def export_summary_csv():
    kpi1 = load_first_metrics()
    kpi2 = load_third_metrics()
    rows = [
        ["SEO流入", kpi1["seo_traffic"]],
        ["LP訪問", kpi1["lp_visits"]],
        ["CTAクリック", kpi1["cta_clicks"]],
        ["CV", kpi1["conversions"]],
        ["CTA率", kpi1["cta_rate"]],
        ["CVR", kpi1["cvr"]],
        ["売上", kpi1["revenue"]],
        ["コスト", kpi1["cost"]],
        ["利益", kpi1["profit"]],
        ["Impressions", kpi2["impressions"]],
        ["Clicks", kpi2["clicks"]],
        ["Search CTR", kpi2["ctr"]],
        ["平均順位", kpi2["avg_position"]],
        ["公開記事", kpi2["published_articles"]],
    ]
    output = io.StringIO()
    output.write("metric,value\n")
    for r in rows:
        output.write(f"{r[0]},{r[1]}\n")
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=gia_research_lab_summary.csv"},
    )


@app.route("/report/pdf")
def report_pdf():
    kpi1 = load_first_metrics()
    kpi2 = load_third_metrics()
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    width, height = A4
    y = height - 50

    p.setFont("Helvetica-Bold", 16)
    p.drawString(40, y, REPORT_NAME)
    y -= 24
    p.setFont("Helvetica", 10)
    p.drawString(40, y, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    y -= 28

    lines = [
        f"SEO流入: {kpi1['seo_traffic']}",
        f"LP訪問: {kpi1['lp_visits']}",
        f"CTAクリック: {kpi1['cta_clicks']}",
        f"CV: {kpi1['conversions']}",
        f"CTA率: {kpi1['cta_rate']:.1%}",
        f"CVR: {kpi1['cvr']:.1%}",
        f"売上: {kpi1['revenue']:,.0f}",
        f"コスト: {kpi1['cost']:,.0f}",
        f"利益: {kpi1['profit']:,.0f}",
        f"Impressions: {kpi2['impressions']}",
        f"Clicks: {kpi2['clicks']}",
        f"Search CTR: {kpi2['ctr']:.1%}",
        f"平均順位: {kpi2['avg_position']:.1f}",
        f"公開記事: {kpi2['published_articles']}",
        f"未完了タスク: {kpi2['task_open']}",
    ]
    for line in lines:
        p.drawString(40, y, line)
        y -= 16
        if y < 80:
            p.showPage()
            y = height - 50
            p.setFont("Helvetica", 10)
    p.save()
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name="gia_research_lab_report.pdf",
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    app.run(debug=True)
