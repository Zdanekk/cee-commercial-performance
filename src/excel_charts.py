import math
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.series import DataPoint
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import Font
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.data_source import (
    AxDataSource,
    StrRef,
    StrData,
    StrVal
)
from openpyxl.drawing.line import LineProperties
from src.excel_formatting import (
    NAVY,
    TEAL,
    CURRENCY_FORMAT,
    PERCENT_FORMAT,
    format_header,
)


RED = "BF4C52"
GREY = "94A3B8"

def style_chart(chart, title, labels):
    """Apply consistent styling to Excel charts."""

    chart.title = title
    chart.title.overlay = False

    chart.roundedCorners = False

    # Display the axes explicitly

    chart.x_axis.delete = False
    chart.y_axis.delete = False

    chart.x_axis.tickLblPos = "low"
    chart.y_axis.tickLblPos = "low"

    if chart.type == "bar":

        chart.x_axis.axPos = "l"
        chart.y_axis.axPos = "b"

        chart.y_axis.crosses = "max"

    else:

        chart.x_axis.axPos = "b"
        chart.y_axis.axPos = "l"

        chart.y_axis.crosses = "min"

    chart.x_axis.crosses = "autoZero"

    # Units are included in the chart title

    chart.y_axis.title = None

    chart.y_axis.numFmt = '#,##0,"k"'

    # Subtle gridlines

    chart.x_axis.majorGridlines = None

    chart.y_axis.majorGridlines = ChartLines(
        spPr=GraphicalProperties(
            ln=LineProperties(
                solidFill="E2E8F0"
            )
        )
    )

    # Display only numerical data labels

    chart.dataLabels = DataLabelList(
        showVal=True,
        showCatName=False,
        showSerName=False,
        showLegendKey=False,
        showPercent=False,
        showBubbleSize=False,
        showLeaderLines=False,
        dLblPos="outEnd",
        numFmt='#,##0,"k"'
    )

    # Correctly handle text categories and negative values

    for series in chart.series:

        series.invertIfNegative = False

        category_reference = series.cat.numRef.f

        series.cat = AxDataSource(
            strRef=StrRef(
                f=category_reference,
                strCache=StrData(
                    ptCount=len(labels),
                    pt=[
                        StrVal(
                            idx=index,
                            v=str(label)
                        )
                        for index, label in enumerate(labels)
                    ]
                )
            )
        )

    if chart.legend is not None:

        chart.legend.position = "b"
        chart.legend.overlay = False

def add_country_variance_chart(workbook):
    """Visualize revenue variance by country."""

    summary = workbook["Executive Summary"]
    source = workbook["Country Performance"]

    chart = BarChart()

    chart.type = "bar"
    chart.title = "Budget Variance by Country"
    chart.y_axis.title = "Revenue Variance (EUR)"
    chart.legend = None

    chart.width = 23
    chart.height = 10

    # Country names

    categories = Reference(
        source,
        min_col=1,
        min_row=2,
        max_row=source.max_row
    )

    # Budget variance values

    values = Reference(
        source,
        min_col=6,
        min_row=1,
        max_row=source.max_row
    )

    chart.add_data(values, titles_from_data=True)
    chart.set_categories(categories)

    # Apply different colours to positive and negative variance

    variances = [
        source.cell(row=row, column=6).value
        for row in range(2, source.max_row + 1)
    ]

    for index, value in enumerate(variances):

        color = RED if value < 0 else TEAL

        point = DataPoint(
            idx=index,
            invertIfNegative=False
        )

        point.graphicalProperties.solidFill = color
        point.graphicalProperties.line.solidFill = color

        chart.series[0].data_points.append(point)

    chart.x_axis.scaling.orientation = "maxMin"
    chart.x_axis.tickLblPos = "low"

    chart.y_axis.numFmt = "#,##0"
    max_absolute_variance = max(
        abs(value) for value in variances
    )

    step = (
        10 ** math.floor(math.log10(max_absolute_variance))
        if max_absolute_variance > 0
        else 1
    )

    chart.y_axis.scaling.min = math.floor(
        min(min(variances) * 1.3, 0) / step
    ) * step

    chart.y_axis.scaling.max = math.ceil(
        max(max(variances) * 1.3, 0) / step
    ) * step

    chart.y_axis.majorUnit = step

    if max_absolute_variance == 0:
        chart.y_axis.scaling.max = step

    labels = [
        source.cell(row=row, column=1).value
        for row in range(2, source.max_row + 1)
    ]

    style_chart(
        chart,
        "Budget Variance by Country (EUR)",
        labels
    )

    chart.y_axis.tickLblPos = "high"

    chart.series[0].graphicalProperties.solidFill = RED

    chart.gapWidth = 70

    summary.add_chart(chart, "E2")


def add_revenue_forecast_chart(workbook, monthly_outlook):
    """Visualize the three-month revenue outlook."""

    worksheet = workbook["Executive Summary"]

    # Prepare a compact forecast table

    worksheet["A17"] = "Three-Month Revenue Outlook"

    worksheet["A17"].font = Font(
        bold=True,
        size=14,
        color=NAVY
    )

    worksheet.append([])

    headers = [
        "Month",
        "Forecast Revenue",
        "Budget Revenue"
    ]

    for column, header in enumerate(headers, start=1):

        worksheet.cell(
            row=18,
            column=column,
            value=header
        )

    format_header(
        worksheet,
        row=18,
        last_column=3
    )

    for row, record in enumerate(
        monthly_outlook.itertuples(index=False),
        start=19
    ):

        worksheet.cell(
            row=row,
            column=1,
            value=record.month.strftime("%b %Y")
        )

        worksheet.cell(
            row=row,
            column=2,
            value=record.forecast_revenue_eur
        ).number_format = CURRENCY_FORMAT

        worksheet.cell(
            row=row,
            column=3,
            value=record.budget_revenue_eur
        ).number_format = CURRENCY_FORMAT

    last_row = 18 + len(monthly_outlook)

    # Build forecast chart

    chart = BarChart()

    chart.type = "col"
    chart.grouping = "clustered"
    chart.overlap = 0

    chart.title = "Revenue Forecast vs. Budget"
    chart.y_axis.title = "Revenue (EUR)"

    chart.width = 23
    chart.height = 10

    categories = Reference(
        worksheet,
        min_col=1,
        min_row=19,
        max_row=last_row
    )

    values = Reference(
        worksheet,
        min_col=2,
        max_col=3,
        min_row=18,
        max_row=last_row
    )

    chart.add_data(values, titles_from_data=True)
    chart.set_categories(categories)

    chart.series[0].graphicalProperties.solidFill = TEAL
    chart.series[1].graphicalProperties.solidFill = GREY

    for series in chart.series:
        series.graphicalProperties.line.noFill = True

    chart.legend.position = "t"
    chart.y_axis.scaling.min = 0

    chart.y_axis.scaling.max = max(
        monthly_outlook["forecast_revenue_eur"].max(),
        monthly_outlook["budget_revenue_eur"].max()
    ) * 1.25

    chart.y_axis.numFmt = "#,##0"

    labels = monthly_outlook["month"].dt.strftime(
        "%b %Y"
    ).tolist()

    style_chart(
        chart,
        "Revenue Forecast vs. Budget (EUR)",
        labels
    )

    chart.gapWidth = 100

    worksheet.add_chart(chart, "E24")

    # Three-month summary

    total_forecast = monthly_outlook[
        "forecast_revenue_eur"
    ].sum()

    total_budget = monthly_outlook[
        "budget_revenue_eur"
    ].sum()

    total_variance = total_forecast - total_budget

    achievement = (
        total_forecast / total_budget
        if total_budget != 0
        else None
    )

    summary_values = [
        ("Total Forecast Revenue", total_forecast),
        ("Total Budget Revenue", total_budget),
        ("Forecast Variance", total_variance),
        ("Forecast Achievement", achievement)
    ]

    for row, (label, value) in enumerate(
        summary_values,
        start=last_row + 3
    ):

        worksheet.cell(
            row=row,
            column=1,
            value=label
        ).font = Font(bold=True, color=NAVY)

        value_cell = worksheet.cell(
            row=row,
            column=2,
            value=value
        )

        value_cell.number_format = (
            PERCENT_FORMAT
            if label == "Forecast Achievement"
            else CURRENCY_FORMAT
        )

        if label == "Forecast Variance":
            value_cell.font = Font(
                bold=True,
                color=RED if value < 0 else TEAL
            )

    worksheet.column_dimensions["A"].width = 32
    worksheet.column_dimensions["B"].width = 22
    worksheet.column_dimensions["C"].width = 22
    worksheet.column_dimensions["D"].width = 3

    # Data disclosure

    note_row = last_row + 8

    worksheet.merge_cells(
        start_row=note_row,
        start_column=1,
        end_row=note_row,
        end_column=3
    )

    worksheet.cell(
        row=note_row,
        column=1,
        value="Illustrative analysis based on synthetic data."
    ).font = Font(
        italic=True,
        color=GREY
    )


def add_report_charts(workbook, monthly_outlook):
    """Add charts to the executive summary worksheet."""

    add_country_variance_chart(workbook)
    
    add_revenue_forecast_chart(
        workbook,
        monthly_outlook
    )

def add_management_insights(workbook, insights):
    """Display management commentary in Executive Summary."""

    worksheet = workbook["Executive Summary"]

    row = worksheet.max_row + 3

    worksheet.merge_cells(
        start_row=row,
        start_column=1,
        end_row=row,
        end_column=3
    )

    worksheet.cell(
        row=row,
        column=1,
        value="Management Insights"
    ).font = Font(
        bold=True,
        size=14,
        color=NAVY
    )

    row += 2

    from openpyxl.styles import Alignment

    for title, description in insights:

        worksheet.merge_cells(
            start_row=row,
            start_column=1,
            end_row=row,
            end_column=3
        )

        worksheet.cell(
            row=row,
            column=1,
            value=title
        ).font = Font(
            bold=True,
            size=11,
            color=NAVY
        )

        row += 1

        worksheet.merge_cells(
            start_row=row,
            start_column=1,
            end_row=row,
            end_column=3
        )

        cell = worksheet.cell(
            row=row,
            column=1,
            value=description
        )

        cell.font = Font(
            name="Calibri",
            size=11,
            color=NAVY
        )

        cell.alignment = Alignment(
            wrap_text=True,
            vertical="center"
        )

        worksheet.row_dimensions[row].height = 65

        row += 2