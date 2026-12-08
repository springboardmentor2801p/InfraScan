"""
Milestone 4: Automated Inspection Report Generation System
==========================================================
Implements PDF Section 5 Module 19:
Generates structured civil engineering inspection reports across multiple formats:
- PDF: Formal inspection document (ReportLab) with asset metadata,
  crack measurements, telemetry tables, and PE sign-off verification stamp
- Excel (.xlsx): Multi-sheet workbook (OpenPyXL) with formatted styles
- CSV: Compact tabular records
- JSON: Complete API data payload
"""

from Milestone_4.reporting_system.report_generator import (
    generate_pdf_report,
    generate_excel_report,
    generate_csv_report,
)

__all__ = [
    "generate_pdf_report",
    "generate_excel_report",
    "generate_csv_report",
]
