from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter


# Colour palette

NAVY = "334155"
TEAL = "26998C"
WHITE = "FFFFFF"
LIGHT_GREY = "F1F5F9"

NEGATIVE_FILL = "FEE2E2"
NEGATIVE_FONT = "991B1B"

POSITIVE_FILL = "DCFCE7"
POSITIVE_FONT = "166534"


# Excel number formats

CURRENCY_FORMAT = '"€"#,##0.00;-"€"#,##0.00'
PERCENT_FORMAT = "0.00%"
INTEGER_FORMAT = "#,##0"
DECIMAL_FORMAT = "#,##0.00"
DATE_FORMAT = "mmm yyyy"


def format_header(worksheet, row, last_column):
    """Apply consistent styling to table headers."""

    for column in range(1, last_column + 1):

        cell = worksheet.cell(row=row, column=column)

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor=NAVY
        )

        cell.font = Font(
            name="Calibri",
            bold=True,
            color=WHITE,
            size=11
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    worksheet.row_dimensions[row].height = 32


def format_section_title(worksheet, row, last_column):
    """Style titles above individual report tables."""

    worksheet.merge_cells(
        start_row=row,
        start_column=1,
        end_row=row,
        end_column=last_column
    )

    cell = worksheet.cell(row=row, column=1)

    cell.font = Font(
        name="Calibri",
        bold=True,
        color=NAVY,
        size=14
    )

    cell.alignment = Alignment(vertical="center")

    worksheet.row_dimensions[row].height = 28


def add_variance_formatting(
    worksheet,
    column,
    first_row,
    last_row,
    threshold=0
):
    """Highlight results above and below their benchmark."""

    letter = get_column_letter(column)

    cell_range = f"{letter}{first_row}:{letter}{last_row}"

    worksheet.conditional_formatting.add(
        cell_range,
        CellIsRule(
            operator="lessThan",
            formula=[str(threshold)],
            fill=PatternFill(
                fill_type="solid",
                fgColor=NEGATIVE_FILL
            ),
            font=Font(color=NEGATIVE_FONT)
        )
    )

    worksheet.conditional_formatting.add(
        cell_range,
        CellIsRule(
            operator="greaterThanOrEqual",
            formula=[str(threshold)],
            fill=PatternFill(
                fill_type="solid",
                fgColor=POSITIVE_FILL
            ),
            font=Font(color=POSITIVE_FONT)
        )
    )


def format_table(worksheet, header_row, last_row):
    """Format a table according to its column names."""

    headers = {
        cell.column: str(cell.value)
        for cell in worksheet[header_row]
        if cell.value is not None
    }

    last_column = max(headers)

    format_header(
        worksheet,
        header_row,
        last_column
    )

    for column, header in headers.items():

        for row in range(header_row + 1, last_row + 1):

            cell = worksheet.cell(row=row, column=column)

            cell.font = Font(
                name="Calibri",
                size=11,
                color=NAVY
            )

            cell.alignment = Alignment(vertical="center")

            if (row - header_row) % 2 == 0:

                cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor=LIGHT_GREY
                )

            if header.endswith("_eur"):
                cell.number_format = CURRENCY_FORMAT

            elif header.endswith("_pct"):
                cell.number_format = PERCENT_FORMAT

            elif header == "month":
                cell.number_format = DATE_FORMAT

            elif header in [
                "mae_packs",
                "total_absolute_error",
                "total_error"
            ]:
                cell.number_format = DECIMAL_FORMAT

            elif header.endswith("_packs") or header in [
                "observations",
                "horizon_month"
            ]:
                cell.number_format = INTEGER_FORMAT

        if (
            "variance" in header
            or header in [
                "volume_effect_eur",
                "price_effect_eur"
            ]
        ):

            add_variance_formatting(
                worksheet,
                column,
                header_row + 1,
                last_row
            )

        elif header.endswith("achievement_pct"):

            add_variance_formatting(
                worksheet,
                column,
                header_row + 1,
                last_row,
                threshold=1
            )

        # Convert technical column names into report labels

        worksheet.cell(
            row=header_row,
            column=column
        ).value = (
            header
            .replace("_eur", " (EUR)")
            .replace("_pct", " (%)")
            .replace("_", " ")
            .title()
            .replace("Eur", "EUR")
            .replace("Wape", "WAPE")
            .replace("Mae", "MAE")
            .replace("Asp", "ASP")
            .replace("Id", "ID")
        )


def format_executive_summary(worksheet):
    """Apply KPI-specific number formats."""

    format_table(
        worksheet,
        header_row=1,
        last_row=worksheet.max_row
    )

    percentage_kpis = {
        "Budget Variance %",
        "Target Achievement",
        "Gross Margin",
        "YoY Growth"
    }

    volume_kpis = {
        "Actual Volume (Packs)",
        "Budget Volume (Packs)"
    }

    for row in range(2, worksheet.max_row + 1):

        label = worksheet.cell(row=row, column=1)
        value = worksheet.cell(row=row, column=2)

        label.font = Font(
            name="Calibri",
            bold=True,
            color=NAVY
        )

        if label.value in percentage_kpis:
            value.number_format = PERCENT_FORMAT

        elif label.value in volume_kpis:
            value.number_format = INTEGER_FORMAT

        elif isinstance(value.value, (int, float)):
            value.number_format = CURRENCY_FORMAT

        if label.value in [
            "Budget Variance",
            "Budget Variance %",
            "YoY Growth"
        ]:

            add_variance_formatting(
                worksheet,
                column=2,
                first_row=row,
                last_row=row
            )

        elif label.value == "Target Achievement":

            add_variance_formatting(
                worksheet,
                column=2,
                first_row=row,
                last_row=row,
                threshold=1
            )


def format_sectioned_sheet(worksheet):
    """Detect and format worksheets containing multiple tables."""

    row = 1

    while row <= worksheet.max_row:

        values = [
            cell.value
            for cell in worksheet[row]
            if cell.value is not None
        ]

        if len(values) == 1:

            title_row = row
            header_row = row + 1

            last_row = header_row

            while (
                last_row + 1 <= worksheet.max_row
                and worksheet.cell(
                    row=last_row + 1,
                    column=1
                ).value is not None
            ):
                last_row += 1

            format_section_title(
                worksheet,
                title_row,
                worksheet.max_column
            )

            format_table(
                worksheet,
                header_row,
                last_row
            )

            row = last_row + 1

        else:
            row += 1


def autofit_columns(worksheet):
    """Set column widths based on worksheet content."""

    for column in worksheet.columns:

        column_number = column[0].column

        max_length = max(
            (
                len(str(cell.value))
                for cell in column
                if cell.value is not None
            ),
            default=10
        )

        width = min(max(max_length + 3, 14), 55)

        worksheet.column_dimensions[
            get_column_letter(column_number)
        ].width = width


def format_workbook(workbook):
    """Apply consistent formatting to the management report."""

    for worksheet in workbook.worksheets:

        worksheet.sheet_view.showGridLines = False

        worksheet.freeze_panes = "A2"

        if worksheet.title == "Executive Summary":

            format_executive_summary(worksheet)

        elif worksheet.title in [
            "Sales Forecast",
            "Forecast Accuracy"
        ]:

            format_sectioned_sheet(worksheet)

            worksheet.freeze_panes = "A3"

        else:

            format_table(
                worksheet,
                header_row=1,
                last_row=worksheet.max_row
            )

            worksheet.auto_filter.ref = worksheet.dimensions

        if worksheet.title == "Data Quality":

            for row in range(2, worksheet.max_row + 1):

                cell = worksheet.cell(row=row, column=3)

                if cell.value == "PASS":

                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor=POSITIVE_FILL
                    )

                    cell.font = Font(
                        bold=True,
                        color=POSITIVE_FONT
                    )

                elif cell.value == "FAIL":

                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor=NEGATIVE_FILL
                    )

                    cell.font = Font(
                        bold=True,
                        color=NEGATIVE_FONT
                    )

        autofit_columns(worksheet)

        worksheet.sheet_properties.tabColor = NAVY

    workbook["Executive Summary"].sheet_properties.tabColor = TEAL
    workbook["Sales Forecast"].sheet_properties.tabColor = TEAL