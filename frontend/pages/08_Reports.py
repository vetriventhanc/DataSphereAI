import re
import html
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import pandas as pd
import plotly.express as px
from io import BytesIO
from datetime import datetime

import streamlit as st

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether,
    PageBreak,
    Image,
)

from frontend.services.api_client import api_client
from frontend.services.dataset_service import (
    get_datasets,
    get_dataset_kpis,
    get_dataset_visualizations,
)
from frontend.services.dataset_context_service import build_dataset_context

from frontend.services.dataset_service import get_dataset_business_insights


# --------------------------------------------------
# Page Configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Business Intelligence Reports | DataSphereAI",
    page_icon="📊",
    layout="wide",
)


# --------------------------------------------------
# PDF Generation
# --------------------------------------------------

def normalize_pdf_text(text):
    """Normalize unsupported Unicode characters for standard PDF fonts."""

    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2022": "-",
        "\u2026": "...",
        "\u00a0": " ",
        "\u20b9": "INR ",
        "\u20ac": "EUR ",
        "\u00a3": "GBP ",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    return text.encode("latin-1", errors="replace").decode("latin-1")



def markdown_to_pdf_story(report, styles):
    """Convert Markdown content into professionally styled PDF elements."""

    story = []
    lines = report.splitlines()
    index = 0

    available_width = A4[0] - 40 * mm

    def format_inline(text):
        text = html.escape(normalize_pdf_text(text))

        text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
        text = re.sub(r"\*(.*?)\*", r"<i>\1</i>", text)
        text = re.sub(
            r"`(.*?)`",
            r"<font name='Courier'>\1</font>",
            text,
        )

        return text

    while index < len(lines):

        line = lines[index].strip()

        if not line:
            story.append(Spacer(1, 5))
            index += 1
            continue

        # Markdown tables
        if line.startswith("|") and "|" in line[1:]:

            table_lines = []

            while (
                index < len(lines)
                and lines[index].strip().startswith("|")
            ):
                table_lines.append(lines[index].strip())
                index += 1

            rows = []

            for table_line in table_lines:

                cells = [
                    cell.strip()
                    for cell in table_line.strip("|").split("|")
                ]

                # Skip Markdown separator rows.
                if all(
                    re.fullmatch(r"[-: ]+", cell or " ")
                    for cell in cells
                ):
                    continue

                formatted_cells = []

                for cell_index, cell in enumerate(cells):

                    cell_content = format_inline(cell)

                    cell_style = (
                        styles["table_header_cell"]
                        if not rows
                        else styles["table_cell"]
                    )

                    formatted_cells.append(
                        Paragraph(cell_content, cell_style)
                    )

                rows.append(formatted_cells)

            if rows:

                column_count = max(len(row) for row in rows)

                for row in rows:
                    while len(row) < column_count:
                        row.append(
                            Paragraph("", styles["table_cell"])
                        )

                column_width = available_width / column_count

                table = Table(
                    rows,
                    colWidths=[column_width] * column_count,
                    repeatRows=1,
                    hAlign="LEFT",
                )

                table_commands = [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#17365D"),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.4,
                        colors.HexColor("#D9E2F3"),
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "TOP",
                    ),
                    (
                        "LEFTPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                    (
                        "RIGHTPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                ]

                for row_index in range(1, len(rows)):
                    if row_index % 2 == 0:
                        table_commands.append(
                            (
                                "BACKGROUND",
                                (0, row_index),
                                (-1, row_index),
                                colors.HexColor("#F1F5F9"),
                            )
                        )

                table.setStyle(TableStyle(table_commands))

                story.append(Spacer(1, 6))
                story.append(table)
                story.append(Spacer(1, 10))

            continue

        # Main heading
        if line.startswith("# "):

            heading = format_inline(line[2:])

            story.append(
                KeepTogether([
                    Paragraph(
                        heading,
                        styles["section_heading"],
                    )
                ])
            )

            index += 1
            continue

        # Subheading
        if line.startswith("## "):

            heading = format_inline(line[3:])

            story.append(
                Paragraph(
                    heading,
                    styles["subheading"],
                )
            )

            index += 1
            continue

        # Smaller heading
        if line.startswith("### "):

            heading = format_inline(line[4:])

            story.append(
                Paragraph(
                    heading,
                    styles["small_heading"],
                )
            )

            index += 1
            continue

        # Horizontal rule
        if line in ("---", "***", "___"):

            story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.7,
                    color=colors.HexColor("#CBD5E1"),
                    spaceBefore=5,
                    spaceAfter=10,
                )
            )

            index += 1
            continue

        # Bullet points
        if line.startswith(("- ", "* ", "+ ")):

            content = format_inline(line[2:])

            story.append(
                Paragraph(
                    "&#8226;&nbsp;&nbsp;" + content,
                    styles["bullet"],
                )
            )

            index += 1
            continue

        # Numbered lists
        numbered_match = re.match(
            r"^(\d+)[.)]\s+(.*)",
            line,
        )

        if numbered_match:

            number = numbered_match.group(1)
            content = format_inline(numbered_match.group(2))

            story.append(
                Paragraph(
                    f"<b>{number}.</b>&nbsp;&nbsp;{content}",
                    styles["bullet"],
                )
            )

            index += 1
            continue

        # Normal paragraph
        content = format_inline(line)

        story.append(
            Paragraph(
                content,
                styles["body"],
            )
        )

        index += 1

    return story

def matplotlib_figure_to_pdf_image(fig, width=155 * mm):
    """Convert a Matplotlib figure into a PDF-compatible image."""

    image_buffer = BytesIO()

    fig.savefig(
        image_buffer,
        format="png",
        dpi=180,
        bbox_inches="tight",
        facecolor="white"
    )

    image_buffer.seek(0)

    chart_image = Image(
        image_buffer,
        width=width,
        height=90 * mm,
        kind="proportional"
    )

    chart_image.hAlign = "CENTER"

    plt.close(fig)

    return chart_image

def create_pdf_report(report, dataset_name, dataset_id, generated_at,visualization_data=None):
    """Create a professionally formatted executive summary PDF."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=25 * mm,
        bottomMargin=20 * mm,
        title="DataSphereAI Executive Summary",
        author="DataSphereAI",
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=29,
            textColor=colors.HexColor("#17365D"),
            alignment=TA_CENTER,
            spaceAfter=10,
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=15,
            textColor=colors.HexColor("#64748B"),
            alignment=TA_CENTER,
            spaceAfter=5,
        )
    )

    styles.add(
        ParagraphStyle(
            name="section_heading",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            textColor=colors.HexColor("#17365D"),
            spaceBefore=13,
            spaceAfter=8,
            keepWithNext=True,
        )
    )

    styles.add(
        ParagraphStyle(
            name="subheading",
            parent=styles["Heading2"],
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#245B8F"),
            spaceBefore=9,
            spaceAfter=5,
            keepWithNext=True,
        )
    )

    styles.add(
        ParagraphStyle(
            name="small_heading",
            parent=styles["Heading3"],
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#245B8F"),
            spaceBefore=7,
            spaceAfter=4,
            keepWithNext=True,
        )
    )

    styles.add(
        ParagraphStyle(
            name="body",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=14,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#334155"),
            spaceAfter=6,
        )
    )

    styles.add(
        ParagraphStyle(
            name="bullet",
            parent=styles["BodyText"],
            fontSize=9,
            leading=14,
            leftIndent=12,
            firstLineIndent=-8,
            textColor=colors.HexColor("#334155"),
            spaceAfter=4,
        )
    )

    styles.add(
        ParagraphStyle(
            name="table_cell",
            parent=styles["BodyText"],
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#334155"),
        )
    )

    styles.add(
    ParagraphStyle(
        name="table_header_cell",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=10,
        textColor=colors.white,
    )
)

    story = []

    # DataSphereAI logo
    logo_path = (
        Path(__file__).resolve().parents[1]
        / "assets"
        / "datasphereai_logo.png"
    )

    if logo_path.exists():
        logo = Image(
            str(logo_path),
            width=65 * mm,
            height=65 * mm,
        )
        logo.hAlign = "CENTER"
        story.append(logo)
        story.append(Spacer(1, 12))

    # Report cover heading
    story.append(
        Paragraph(
            "DataSphereAI",
            styles["ReportTitle"],
        )
    )

    story.append(
        Paragraph(
            "BUSINESS INTELLIGENCE REPORT",
            styles["ReportSubtitle"],
        )
    )

    story.append(
    Spacer(1, 8)
)

    story.append(
        HRFlowable(
            width="65%",
            thickness=2,
            color=colors.HexColor("#245B8F"),
            hAlign="CENTER",
            spaceBefore=5,
            spaceAfter=18,
        )
    )

    story.append(
        Paragraph(
            "EXECUTIVE SUMMARY",
            styles["ReportSubtitle"],
        )
    )

    story.append(Spacer(1, 20))

    story.append(Spacer(1, 12))

    # Report metadata
    metadata = [
        [
            Paragraph("<b>Dataset</b>", styles["table_cell"]),
            Paragraph(
                html.escape(normalize_pdf_text(dataset_name)),
                styles["table_cell"],
            ),
        ],
        [
            Paragraph("<b>Dataset ID</b>", styles["table_cell"]),
            Paragraph(
                html.escape(dataset_id),
                styles["table_cell"],
            ),
        ],
        [
            Paragraph("<b>Generated</b>", styles["table_cell"]),
            Paragraph(
                html.escape(generated_at),
                styles["table_cell"],
            ),
        ],
    ]

    metadata_table = Table(
        metadata,
        colWidths=[35 * mm, 125 * mm],
    )

    metadata_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF0F8")),
            ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#F8FAFC")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E2F3")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ])
    )

    story.append(metadata_table)
    story.append(Spacer(1, 18))

    # Start the executive report on a new page.
    story.append(PageBreak())

    story.extend(
        markdown_to_pdf_story(report, styles)
    )


    # Add visual analytics to the executive PDF.
    if isinstance(visualization_data, dict):
        category_data = visualization_data.get(
            "category_revenue", []
        )
        product_data = visualization_data.get(
            "top_products_by_revenue", []
        )
        distribution_data = visualization_data.get(
            "revenue_distribution", []
        )
        daily_data = visualization_data.get(
            "daily_revenue", []
        )

        chart_sections = []

        # 1. Revenue distribution
        if distribution_data:
            fig, ax = plt.subplots(figsize=(9, 4.5))

            labels = [
                item["range"] for item in distribution_data
            ]
            values = [
                item["count"] for item in distribution_data
            ]

            ax.bar(
                range(len(labels)),
                values,
                color="#2878B5"
            )
            ax.set_title("Revenue Distribution")
            ax.set_xlabel("Revenue Range")
            ax.set_ylabel("Number of Transactions")
            ax.set_xticks(range(len(labels)))
            ax.set_xticklabels(
                labels,
                rotation=45,
                ha="right",
                fontsize=7
            )
            ax.grid(axis="y", alpha=0.25)
            fig.tight_layout()

            chart_sections.append(
                matplotlib_figure_to_pdf_image(fig)
            )

        # 2. Top products by revenue
        if product_data:
            fig, ax = plt.subplots(figsize=(9, 5))

            products = [
                item["product"] for item in product_data
            ]
            revenues = [
                item["total_revenue"] for item in product_data
            ]

            ax.barh(
                products[::-1],
                revenues[::-1],
                color="#159A80"
            )
            ax.set_title("Top Products by Revenue")
            ax.set_xlabel("Revenue")
            ax.grid(axis="x", alpha=0.25)
            fig.tight_layout()

            chart_sections.append(
                matplotlib_figure_to_pdf_image(fig)
            )

        # 3. Category revenue contribution
        if category_data:
            fig, ax = plt.subplots(figsize=(9, 4.5))

            categories = [
                item["category"] for item in category_data
            ]
            contributions = [
                item["revenue_contribution"]
                for item in category_data
            ]

            ax.bar(
                categories,
                contributions,
                color="#7456B8"
            )
            ax.set_title("Category Revenue Contribution")
            ax.set_ylabel("Revenue Contribution (%)")
            ax.tick_params(axis="x", rotation=25)
            ax.grid(axis="y", alpha=0.25)
            fig.tight_layout()

            chart_sections.append(
                matplotlib_figure_to_pdf_image(fig)
            )

        # 4. Daily revenue trend
        if daily_data:
            fig, ax = plt.subplots(figsize=(9, 4.5))

            dates = [
                item["date"] for item in daily_data
            ]
            revenues = [
                item["revenue"] for item in daily_data
            ]

            ax.plot(
                dates,
                revenues,
                marker="o",
                markersize=3,
                linewidth=1.5,
                color="#2878B5"
            )
            ax.set_title("Daily Revenue Trend")
            ax.set_xlabel("Date")
            ax.set_ylabel("Revenue")
            ax.tick_params(axis="x", rotation=45)
            ax.grid(alpha=0.25)
            fig.tight_layout()

            chart_sections.append(
                matplotlib_figure_to_pdf_image(fig)
            )

        if chart_sections:
            story.append(PageBreak())

            story.append(
                Paragraph(
                    "VISUAL ANALYTICS",
                    styles["ReportTitle"]
                )
            )

            story.append(Spacer(1, 12))

            for chart in chart_sections:
                story.append(chart)
                story.append(Spacer(1, 16))


    # Footer and page numbers
    def add_page_footer(canvas, doc):

        canvas.saveState()

        canvas.setStrokeColor(
            colors.HexColor("#D9E2F3")
        )

        canvas.line(
            20 * mm,
            15 * mm,
            A4[0] - 20 * mm,
            15 * mm,
        )

        canvas.setFont("Helvetica", 8)

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            20 * mm,
            10 * mm,
            "DataSphereAI | Executive Summary",
        )

        canvas.drawRightString(
            A4[0] - 20 * mm,
            10 * mm,
            f"Page {doc.page}",
        )

        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_page_footer,
        onLaterPages=add_page_footer,
    )

    buffer.seek(0)

    return buffer.getvalue()


# --------------------------------------------------
# Page Header
# --------------------------------------------------

st.title("📊 Business Intelligence Reports")

st.caption(
    "Generate AI-powered executive summaries and "
    "business intelligence reports from your datasets."
)

st.divider()

# --------------------------------------------------
# Executive KPI Dashboard
# --------------------------------------------------

def display_executive_kpis(dataset_id: str):

    response = get_dataset_kpis(dataset_id)

    if not response or response.get("success") is not True:
        st.warning("Unable to load executive KPI metrics.")
        return

    kpis = response.get("data", {})

    total_transactions = kpis.get("total_transactions", 0)
    total_revenue = kpis.get("total_revenue")
    average_order_value = kpis.get("average_order_value")
    unique_products = kpis.get("unique_products")

    st.subheader("📈 Executive Performance Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="Total Transactions",
            value=f"{total_transactions:,}"
        )

    with col2:
        st.metric(
            label="Total Revenue",
            value=(
                f"{total_revenue:,.2f}"
                if total_revenue is not None
                else "N/A"
            )
        )

    with col3:
        st.metric(
            label="Average Order Value",
            value=(
                f"{average_order_value:,.2f}"
                if average_order_value is not None
                else "N/A"
            )
        )

    with col4:
        st.metric(
            label="Unique Products",
            value=(
                f"{unique_products:,}"
                if unique_products is not None
                else "N/A"
            )
        )

    st.caption(
        "Metrics are calculated directly from the complete dataset. "
        "Currency units are not displayed because the dataset does not "
        "specify a currency."
    )

    st.divider()

# --------------------------------------------------
# Executive Business Intelligence Charts
# --------------------------------------------------

def display_executive_visualizations(dataset_id: str):

    response = get_dataset_visualizations(dataset_id)

    if not response or response.get("success") is not True:
        st.warning("Unable to load dataset visualizations.")
        return

    data = response.get("data", {})
    available = data.get("available_charts", {})

    st.subheader("📊 Business Performance Analytics")

    # --------------------------------------------------
    # Revenue Distribution
    # --------------------------------------------------

    if available.get("revenue_distribution"):

        revenue_df = pd.DataFrame(
            data.get("revenue_distribution", [])
        )

        if not revenue_df.empty:

            st.markdown("### Revenue Distribution")

            fig_revenue = px.bar(
                revenue_df,
                x="range",
                y="count",
                title="Number of Transactions by Revenue Range",
                labels={
                    "range": "Revenue Range",
                    "count": "Number of Transactions"
                },
                text="count"
            )

            fig_revenue.update_layout(
                template="plotly_dark",
                xaxis_title="Revenue Range",
                yaxis_title="Transactions",
                showlegend=False
            )

            st.plotly_chart(
                fig_revenue,
                use_container_width=True
            )

    # --------------------------------------------------
    # Top Products and Category Performance
    # --------------------------------------------------

    col1, col2 = st.columns(2)

    with col1:

        if available.get("top_products"):

            product_df = pd.DataFrame(
                data.get("top_products", [])
            )

            if not product_df.empty:

                st.markdown("### 🏆 Top 10 Products")

                product_df = product_df.sort_values(
                    "orders",
                    ascending=True
                )

                fig_products = px.bar(
                    product_df,
                    x="orders",
                    y="product",
                    orientation="h",
                    title="Most Frequently Purchased Products",
                    labels={
                        "orders": "Number of Orders",
                        "product": "Product"
                    },
                    text="orders"
                )

                fig_products.update_layout(
                    template="plotly_dark",
                    showlegend=False
                )

                st.plotly_chart(
                    fig_products,
                    use_container_width=True
                )

        else:

            st.info("Product information is unavailable.")

    with col2:

        if available.get("category_performance"):

            category_df = pd.DataFrame(
                data.get("category_performance", [])
            )

            if not category_df.empty:

                st.markdown("### 📦 Category Performance")

                fig_categories = px.pie(
                    category_df,
                    names="category",
                    values="transactions",
                    title="Transaction Distribution by Category",
                    hole=0.45
                )

                fig_categories.update_layout(
                    template="plotly_dark"
                )

                st.plotly_chart(
                    fig_categories,
                    use_container_width=True
                )

        else:

            st.info("Category information is unavailable.")

    # --------------------------------------------------
    # Daily Revenue Trend
    # --------------------------------------------------

    if available.get("daily_revenue"):

        daily_df = pd.DataFrame(
            data.get("daily_revenue", [])
        )

        if not daily_df.empty:

            daily_df["date"] = pd.to_datetime(
                daily_df["date"]
            )

            daily_df = daily_df.sort_values("date")

            st.markdown("### 📅 Daily Revenue Trend")

            fig_daily = px.line(
                daily_df,
                x="date",
                y="revenue",
                title="Revenue Over Time",
                markers=True,
                labels={
                    "date": "Order Date",
                    "revenue": "Revenue"
                }
            )

            fig_daily.update_layout(
                template="plotly_dark",
                xaxis_title="Date",
                yaxis_title="Revenue"
            )

            st.plotly_chart(
                fig_daily,
                use_container_width=True
            )

    st.caption(
        "Visualizations are calculated from the complete dataset. "
        "Revenue values use the dataset's original unspecified currency units."
    )

    st.divider()

# --------------------------------------------------
# Advanced Revenue Performance Analytics
# --------------------------------------------------

def display_revenue_performance(dataset_id: str):

    response = get_dataset_visualizations(dataset_id)

    if not response or response.get("success") is not True:
        st.warning("Unable to load revenue performance analysis.")
        return

    data = response.get("data", {})
    available = data.get("available_charts", {})

    st.subheader("💰 Advanced Revenue Performance")

    # --------------------------------------------------
    # Category-wise Revenue
    # --------------------------------------------------

    if available.get("category_revenue"):

        category_df = pd.DataFrame(
            data.get("category_revenue", [])
        )

        if not category_df.empty:

            st.markdown("### Category-wise Revenue")

            category_df = category_df.sort_values(
                "total_revenue",
                ascending=True
            )

            fig_category_revenue = px.bar(
                category_df,
                x="total_revenue",
                y="category",
                orientation="h",
                text="total_revenue",
                title="Revenue Generated by Product Category",
                labels={
                    "total_revenue": "Total Revenue",
                    "category": "Category"
                },
                hover_data=[
                    "transactions",
                    "revenue_contribution"
                ]
            )

            fig_category_revenue.update_layout(
                template="plotly_dark",
                showlegend=False
            )

            st.plotly_chart(
                fig_category_revenue,
                use_container_width=True
            )

    # --------------------------------------------------
    # Top Products by Revenue
    # --------------------------------------------------

    col1, col2 = st.columns(2)

    with col1:

        if available.get("top_products_by_revenue"):

            product_revenue_df = pd.DataFrame(
                data.get("top_products_by_revenue", [])
            )

            if not product_revenue_df.empty:

                st.markdown("### 🏆 Top Products by Revenue")

                product_revenue_df = product_revenue_df.sort_values(
                    "total_revenue",
                    ascending=True
                )

                fig_product_revenue = px.bar(
                    product_revenue_df,
                    x="total_revenue",
                    y="product",
                    orientation="h",
                    text="total_revenue",
                    title="Highest Revenue-Generating Products",
                    labels={
                        "total_revenue": "Total Revenue",
                        "product": "Product"
                    },
                    hover_data=[
                        "orders",
                        "average_revenue"
                    ]
                )

                fig_product_revenue.update_layout(
                    template="plotly_dark",
                    showlegend=False
                )

                st.plotly_chart(
                    fig_product_revenue,
                    use_container_width=True
                )

    # --------------------------------------------------
    # Category Revenue Contribution
    # --------------------------------------------------

    with col2:

        if available.get("category_revenue_contribution"):

            contribution_df = pd.DataFrame(
                data.get("category_revenue_contribution", [])
            )

            if not contribution_df.empty:

                st.markdown("### 📊 Revenue Contribution")

                fig_contribution = px.pie(
                    contribution_df,
                    names="category",
                    values="revenue_contribution",
                    title="Percentage of Total Revenue",
                    hole=0.45
                )

                fig_contribution.update_traces(
                    textposition="inside",
                    textinfo="percent+label"
                )

                fig_contribution.update_layout(
                    template="plotly_dark"
                )

                st.plotly_chart(
                    fig_contribution,
                    use_container_width=True
                )

    # --------------------------------------------------
    # Product Performance Comparison
    # --------------------------------------------------

    if available.get("product_performance"):

        performance_df = pd.DataFrame(
            data.get("product_performance", [])
        )

        if not performance_df.empty:

            st.markdown("### 📈 Product Performance Comparison")

            fig_performance = px.scatter(
                performance_df,
                x="orders",
                y="total_revenue",
                size="average_revenue",
                color="product",
                hover_name="product",
                hover_data=[
                    "orders",
                    "total_revenue",
                    "average_revenue"
                ],
                title="Product Orders vs Revenue",
                labels={
                    "orders": "Number of Orders",
                    "total_revenue": "Total Revenue",
                    "average_revenue": "Average Revenue"
                }
            )

            fig_performance.update_layout(
                template="plotly_dark"
            )

            st.plotly_chart(
                fig_performance,
                use_container_width=True
            )

    st.caption(
        "Revenue performance is calculated from actual transaction records. "
        "Revenue values use the dataset's original unspecified currency units."
    )

    st.divider()


# --------------------------------------------------


# --------------------------------------------------
# AI-Powered Business Insights
# --------------------------------------------------

def display_business_insights(dataset_id: str):
    """Display objective business findings calculated by the backend."""

    response = get_dataset_business_insights(dataset_id)

    if not response or response.get("success") is not True:
        st.warning("Unable to load business insights.")
        return

    data = response.get("data", {})
    insights = data.get("insights", [])
    summary = data.get("summary", {})
    available = data.get("available_analyses", {})

    st.subheader("🧠 AI-Powered Business Insights")
    st.caption(
        "These findings are calculated from the dataset using the "
        "Business Insights Engine."
    )

    # Keep scalar values in KPI cards; render nested structures separately.
    scalar_items = [
        (label, value)
        for label, value in summary.items()
        if isinstance(value, (int, float)) and not isinstance(value, bool)
    ]
    detailed_items = [
        (label, value)
        for label, value in summary.items()
        if not (isinstance(value, (int, float)) and not isinstance(value, bool))
    ]

    if scalar_items:
        st.markdown("#### Key Metrics")
        columns = st.columns(min(len(scalar_items), 4))
        for index, (label, value) in enumerate(scalar_items):
            display_value = (
                f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"
            )
            with columns[index % len(columns)]:
                st.metric(
                    label=str(label).replace("_", " ").title(),
                    value=display_value,
                )

    if detailed_items:
        st.markdown("#### Detailed Metrics")
        for label, value in detailed_items:
            title = str(label).replace("_", " ").title()
            with st.expander(title, expanded=False):
                if isinstance(value, list) and value and all(
                    isinstance(item, dict) for item in value
                ):
                    st.dataframe(pd.DataFrame(value), use_container_width=True)
                elif isinstance(value, dict):
                    # Show dictionary entries as readable label/value rows.
                    detail_rows = [
                        {
                            "Metric": str(key).replace("_", " ").title(),
                            "Value": (
                                f"{item:,.2f}"
                                if isinstance(item, float)
                                else f"{item:,}"
                                if isinstance(item, int) and not isinstance(item, bool)
                                else str(item)
                            ),
                        }
                        for key, item in value.items()
                    ]
                    st.dataframe(pd.DataFrame(detail_rows), hide_index=True, use_container_width=True)
                else:
                    st.write(value)

    if insights:
        st.markdown("#### Findings")
        for index, insight in enumerate(insights, start=1):
            title = insight.get("title", f"Finding {index}")
            finding = insight.get("finding", "No description provided.")
            evidence = insight.get("evidence", {})

            with st.expander(f"{index}. {title}", expanded=(index == 1)):
                st.write(finding)
                if evidence:
                    st.markdown("**Supporting evidence**")
                    evidence_columns = st.columns(2)
                    for evidence_index, (key, value) in enumerate(evidence.items()):
                        label = str(key).replace("_", " ").title()
                        if isinstance(value, (int, float)) and not isinstance(value, bool):
                            shown_value = f"{value:,.2f}" if isinstance(value, float) else f"{value:,}"
                        elif isinstance(value, (dict, list)):
                            shown_value = None
                        else:
                            shown_value = str(value)

                        with evidence_columns[evidence_index % 2]:
                            if shown_value is not None:
                                st.write(f"**{label}:** {shown_value}")
                            else:
                                st.write(f"**{label}:**")
                                st.json(value)
    else:
        st.info("No business insights were identified for this dataset.")

    enabled_analyses = [
        name.replace("_", " ").title()
        for name, enabled in available.items()
        if enabled
    ]
    if enabled_analyses:
        st.caption("Available analyses: " + ", ".join(enabled_analyses))

    st.warning(
        "Interpretation note: revenue is shown in the dataset's original "
        "unspecified units. Detected anomalies are statistical flags only; "
        "they do not by themselves indicate data errors or fraud. "
        "Revenue does not establish profit or profit margin."
    )

    # Ask Gemini to interpret the backend-calculated findings.
    st.markdown("#### Gemini Interpretation and Recommendations")
    ai_result_key = f"business_insights_ai_{dataset_id}"

    if st.button(
        "✨ Generate AI Interpretation",
        key=f"generate_business_ai_{dataset_id}",
        type="primary",
        use_container_width=True,
    ):
        
        question = """
Act as a senior Business Intelligence Analyst reviewing a retail dataset.

Analyze only the calculated findings supplied in the DataSphereAI context.

## Required response structure

### 1. Executive Interpretation
- Summarize the most important verified business metrics.
- Identify the leading revenue category and highest-revenue product.
- Distinguish revenue performance from transaction frequency.

### 2. Evidence-Based Opportunities
- Identify opportunities directly supported by the results.
- Explain the numerical evidence behind each opportunity.
- Clearly label possible opportunities as hypotheses requiring validation.

### 3. Potential Business Risks
- Explain revenue concentration using the actual percentages.
- Discuss statistical revenue anomalies without assuming they are errors or fraud.
- Identify limitations in the available dataset.

### 4. Prioritized Recommendations
Provide up to five practical recommendations.

For each recommendation include:
- Action: What should the business do?
- Evidence: Which supplied metric supports it?
- Expected benefit: What could improve?
- Validation: How should the business evaluate the result?

### 5. Data Limitations
Explain what cannot be concluded from the supplied data.

## Strict analytical rules

1. Never invent numbers, trends, causes or business facts.
2. Never confuse product order frequency with revenue contribution.
3. Do not call a category underperforming without business targets,
   cost data or additional context.
4. Do not claim profitability or profit margins.
5. Do not assume a currency.
6. Do not assume customer behaviour or market demand.
7. Treat IQR anomalies as statistical observations requiring investigation.
8. A sample of 100 transactions does not establish long-term trends.
9. Do not recommend increasing or reducing inventory without stock,
   demand and operational data.
10. Clearly distinguish verified facts, interpretations and hypotheses.

Use professional, concise language suitable for management.
Support every important conclusion with supplied numerical evidence.
"""

        try:
            with st.spinner("Gemini is interpreting the business findings..."):
                ai_response = api_client.post(
                    "/api/v1/nlp/ask",
                    {
                        "question": question,
                        "context": json.dumps(data, ensure_ascii=False, default=str),
                    },
                )

            if ai_response and ai_response.get("success") is True:
                ai_answer = ai_response.get("answer", "").strip()
                if ai_answer:
                    st.session_state[ai_result_key] = ai_answer
                    st.success("AI interpretation generated successfully.")
                else:
                    st.error("Gemini returned an empty interpretation.")
            else:
                error_message = (
                    ai_response.get("error", "Unknown API error")
                    if ai_response
                    else "No response received from the API."
                )
                st.error(f"AI interpretation failed: {error_message}")

        except Exception as error:
            st.error(f"Unable to generate AI interpretation: {error}")

    ai_answer = st.session_state.get(ai_result_key)
    if ai_answer:
        st.markdown(ai_answer)

    st.divider()

# Session State
# --------------------------------------------------

if "executive_report" not in st.session_state:
    st.session_state["executive_report"] = None

if "executive_report_dataset" not in st.session_state:
    st.session_state["executive_report_dataset"] = None

if "executive_report_dataset_id" not in st.session_state:
    st.session_state["executive_report_dataset_id"] = None

if "executive_report_generated_at" not in st.session_state:
    st.session_state["executive_report_generated_at"] = None


# --------------------------------------------------
# Dataset Loading
# --------------------------------------------------

@st.cache_data(ttl=30)
def load_datasets():

    response = get_datasets()

    if not response or response.get("success") is not True:
        return []

    return response.get("datasets", [])


datasets = load_datasets()


# --------------------------------------------------
# Report Configuration
# --------------------------------------------------

st.subheader("Executive Summary Generator")

if not datasets:

    st.warning(
        "No datasets found. Upload a dataset before generating reports."
    )

else:

    valid_datasets = [
        dataset
        for dataset in datasets
        if dataset.get("dataset_id")
    ]

    if not valid_datasets:

        st.error("No valid datasets are available.")

    else:

        selected_dataset = st.selectbox(
            "Select Dataset",
            options=valid_datasets,
            format_func=lambda dataset: (
                f"{dataset.get('original_filename', dataset.get('filename', 'Unnamed dataset'))} "
                f"({dataset.get('dataset_id', '')[:8]})"
            ),
            help="The short ID distinguishes datasets with identical filenames.",
        )

        selected_filename = selected_dataset.get(
            "original_filename",
            selected_dataset.get("filename", "Unnamed dataset"),
        )

        selected_dataset_id = selected_dataset["dataset_id"]

        st.info(
            "The report will use dataset profiling, statistical analysis, "
            "correlation analysis, and outlier detection."
        )

        generate_button = st.button(
            "✨ Generate Executive Summary",
            type="primary",
            use_container_width=True,
        )

        # --------------------------------------------------
        # Generate Report
        # --------------------------------------------------

        
        if generate_button:

            try:

                with st.spinner(
                    "Analyzing dataset and preparing executive report..."
                ):

                    
                    # 1. Build existing dataset and EDA context.
                    dataset_context = build_dataset_context(
                        selected_dataset_id
                    )

                    # 2. Retrieve calculated business insights.
                    business_response = get_dataset_business_insights(
                        selected_dataset_id
                    )

                    if (
                        not business_response
                        or business_response.get("success") is not True
                    ):
                        st.error(
                            "Unable to retrieve calculated business insights."
                        )
                        st.stop()

                    business_data = business_response.get("data", {})

                    # 3. Limit context size while preserving both sources.
                    business_context = json.dumps(
                        business_data,
                        ensure_ascii=False,
                        default=str
                    )

                    dataset_context = dataset_context[:8500]
                    business_context = business_context[:5500]

                    complete_context = (
                        "DATASET PROFILING AND EDA RESULTS:\n"
                        f"{dataset_context}\n\n"
                        "CALCULATED BUSINESS INSIGHTS:\n"
                        f"{business_context}"
                    )


                    question = """
Act as a senior Business Intelligence Analyst.

Prepare a professional management-ready Executive Summary.

Use the following sections:

1. EXECUTIVE OVERVIEW
   - Explain the dataset and its business purpose.
   - Summarize dataset size and data quality.

2. KEY PERFORMANCE METRICS
   - Include total transactions and revenue.
   - Include average and median revenue where available.
   - Include relevant quantity and pricing metrics.

3. KEY ANALYTICAL FINDINGS
   - Explain numerical and categorical patterns.
   - Interpret correlations without claiming causation.
   - Discuss statistical anomalies.

4. BUSINESS INSIGHTS
   - Identify five important findings.
   - Include category-level revenue contribution.
   - Include top products by revenue and order frequency.
   - Support findings with actual numerical evidence.

5. BUSINESS RECOMMENDATIONS
   - Provide five practical recommendations.
   - Connect every recommendation to supplied evidence.
   - Include validation methods where appropriate.

6. DATA QUALITY AND LIMITATIONS
   - Explain missing values and duplicate records.
   - Identify missing financial and operational information.
   - Explain limitations of the available sample.

STRICT REQUIREMENTS:

- Use only supplied dataset and calculated analysis results.
- Never invent statistics or business facts.
- Prefer calculated business insights when category revenue
  and product revenue metrics are available.
- Do not contradict supplied backend calculations.
- Distinguish transaction frequency from revenue contribution.
- Clearly distinguish correlation from causation.
- Do not assume a currency.
- Do not infer profitability or profit margins.
- Do not label a category underperforming without business targets.
- Statistical anomalies do not automatically indicate errors or fraud.
- Do not assume market demand, seasonality or customer motivations.
- Clearly identify unavailable information.
- Use professional language and readable Markdown formatting.
"""

                    
                    response = api_client.post(
                        "/api/v1/nlp/ask",
                        {
                            "question": question,
                            "context": complete_context,
                        },
                    )

                    if response and response.get("success") is True:

                        report = response.get("answer", "").strip()

                        if not report:
                            st.error("The AI returned an empty report.")

                        else:

                            st.session_state["executive_report"] = report

                            st.session_state[
                                "executive_report_dataset"
                            ] = selected_filename

                            st.session_state[
                                "executive_report_dataset_id"
                            ] = selected_dataset_id

                            st.session_state[
                                "executive_report_generated_at"
                            ] = datetime.now().strftime(
                                "%d %B %Y, %I:%M %p"
                            )

                            st.success(
                                "Executive summary generated successfully!"
                            )

                    else:

                        error_message = (
                            response.get("error", "Unknown API error")
                            if response
                            else "No response received from the API."
                        )

                        st.error(
                            f"Report generation failed: {error_message}"
                        )

            except Exception as error:

                st.error(
                    f"Unable to generate report: {error}"
                )


# --------------------------------------------------
# Display Executive Report
# --------------------------------------------------

report = st.session_state.get("executive_report")

selected_dataset_id = st.session_state.get(
    "executive_report_dataset_id"
)

if selected_dataset_id:

    display_executive_kpis(selected_dataset_id)

    display_executive_visualizations(
        selected_dataset_id
    )

    display_revenue_performance(
        selected_dataset_id
    )

    display_business_insights(
        selected_dataset_id
    )


if report:

    st.divider()

    st.subheader("📋 Generated Executive Summary")

    st.caption(
        f"Dataset: {st.session_state['executive_report_dataset']}"
    )

    st.caption(
        f"Generated: {st.session_state['executive_report_generated_at']}"
    )

    st.markdown(report)

    st.divider()

    # --------------------------------------------------
    # Export Report
    # --------------------------------------------------

    st.subheader("📥 Export Executive Report")

    col1, col2 = st.columns(2)

    with col1:

        st.download_button(
            label="⬇️ Download Markdown",
            data=report,
            file_name="DataSphereAI_Executive_Summary.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with col2:

        try:

            visualization_response = get_dataset_visualizations(
                st.session_state["executive_report_dataset_id"]
            )

            visualization_data = (
                visualization_response.get("data", {})
                if visualization_response.get("success")
                else {}
            )

            pdf_bytes = create_pdf_report(
                report=report,
                dataset_name=st.session_state[
                    "executive_report_dataset"
                ],
                dataset_id=st.session_state[
                    "executive_report_dataset_id"
                ],
                generated_at=st.session_state[
                    "executive_report_generated_at"
                ],
                visualization_data=visualization_data,
            )

            st.download_button(
                label="📄 Download Professional PDF",
                data=pdf_bytes,
                file_name="DataSphereAI_Executive_Summary.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

        except Exception as error:

            st.error(
                f"PDF generation failed: {error}"
            )

    if st.button(
        "🗑️ Clear Generated Report",
        use_container_width=True,
    ):

        st.session_state["executive_report"] = None
        st.session_state["executive_report_dataset"] = None
        st.session_state["executive_report_dataset_id"] = None
        st.session_state["executive_report_generated_at"] = None

        st.rerun()


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "DataSphereAI | AI-powered Business Intelligence and Reporting"
)