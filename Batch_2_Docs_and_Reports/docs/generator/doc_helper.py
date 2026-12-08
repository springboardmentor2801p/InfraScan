"""
InfraScan Word Document Generation Helper Library
Provides professional styling, XML manipulation, headers/footers, callout boxes,
code blocks, and formatted tables for python-docx.
"""

import os
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

NAVY = RGBColor(30, 58, 138)       # #1E3A8A
BLUE = RGBColor(37, 99, 235)       # #2563EB
SLATE = RGBColor(15, 23, 42)       # #0F172A
BODY_COLOR = RGBColor(51, 65, 85)   # #334155
MUTED = RGBColor(100, 116, 139)    # #64748B
WHITE = RGBColor(255, 255, 255)

def setup_document():
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.different_first_page_header_footer = True
        
        # Setup Header
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("InfraScan — AI-Powered Civil Infrastructure Assessment (Milestone 1 & 2)")
        hrun.font.name = "Calibri"
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = MUTED

        # Setup Footer with Page Number
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        frun = fp.add_run("Page ")
        frun.font.name = "Calibri"
        frun.font.size = Pt(9)
        frun.font.color.rgb = MUTED
        
        # Add Page field
        fldSimple = OxmlElement('w:fldSimple')
        fldSimple.set(qn('w:instr'), 'PAGE')
        fp._p.append(fldSimple)
        
        frun2 = fp.add_run(" of ")
        frun2.font.name = "Calibri"
        frun2.font.size = Pt(9)
        frun2.font.color.rgb = MUTED
        
        fldSimple2 = OxmlElement('w:fldSimple')
        fldSimple2.set(qn('w:instr'), 'NUMPAGES')
        fp._p.append(fldSimple2)

    # Base Normal Style
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Calibri'
    style_normal.font.size = Pt(11)
    style_normal.font.color.rgb = BODY_COLOR
    style_normal.paragraph_format.line_spacing = 1.15
    style_normal.paragraph_format.space_after = Pt(4)

    return doc

def add_title_page(doc):
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(72)
    p_title.paragraph_format.space_after = Pt(12)
    run_title = p_title.add_run("INFRASCAN")
    run_title.font.name = "Calibri"
    run_title.font.size = Pt(36)
    run_title.font.bold = True
    run_title.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(28)
    run_sub = p_sub.add_run("AI-Powered Crack & Damage Assessment for Civil Infrastructure")
    run_sub.font.name = "Calibri"
    run_sub.font.size = Pt(18)
    run_sub.font.bold = True
    run_sub.font.color.rgb = BLUE

    p_desc = doc.add_paragraph()
    p_desc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_desc.paragraph_format.space_after = Pt(48)
    run_desc = p_desc.add_run("Comprehensive Milestone 1 & Milestone 2 Implementation, Architecture,\nDeep Learning Training, and Evidence-Based Verification Report")
    run_desc.font.name = "Calibri"
    run_desc.font.size = Pt(12)
    run_desc.font.italic = True
    run_desc.font.color.rgb = MUTED

    # Meta Table
    meta_table = doc.add_table(rows=6, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_data = [
        ("Candidate / Author:", "B.Tech Student (Artificial Intelligence & Machine Learning)"),
        ("Project Type:", "Undergraduate AI/ML Capstone & Industry Internship Project"),
        ("Working Repository:", "D:\\InfraScan (Single Source of Truth)"),
        ("Primary Technical Mentor:", "Project Mentor (Ma'am) / Evaluation Committee"),
        ("Verification Platform:", "Windows 11 (Python 3.13.5, PyTorch 2.10 CPU, Ultralytics 8.4)"),
        ("Submission Date:", "October 2026 (Milestone 1 & Milestone 2 Final Completion)")
    ]
    for i, (k, v) in enumerate(meta_data):
        row = meta_table.rows[i]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width = Inches(2.2)
        c1.width = Inches(4.3)
        p0 = c0.paragraphs[0]
        r0 = p0.add_run(k)
        r0.font.bold = True
        r0.font.size = Pt(10)
        r0.font.color.rgb = NAVY
        p1 = c1.paragraphs[0]
        r1 = p1.add_run(v)
        r1.font.size = Pt(10)
        r1.font.color.rgb = SLATE

    doc.add_page_break()

def add_toc_placeholder(doc):
    p_toc_title = doc.add_paragraph()
    p_toc_title.paragraph_format.space_before = Pt(12)
    p_toc_title.paragraph_format.space_after = Pt(12)
    r = p_toc_title.add_run("Table of Contents")
    r.font.name = "Calibri"
    r.font.size = Pt(20)
    r.font.bold = True
    r.font.color.rgb = NAVY

    p_info = doc.add_paragraph()
    p_info.paragraph_format.space_after = Pt(18)
    r_info = p_info.add_run(
        "Note: In Microsoft Word, press Ctrl+A followed by F9 (or right-click and select 'Update Field') "
        "to automatically refresh page numbers and heading titles."
    )
    r_info.font.italic = True
    r_info.font.size = Pt(9.5)
    r_info.font.color.rgb = MUTED

    p_fld = doc.add_paragraph()
    run = p_fld.add_run()
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    
    r_elem = run._r
    r_elem.append(fldChar1)
    r_elem.append(instrText)
    r_elem.append(fldChar2)
    r_elem.append(fldChar3)

    doc.add_page_break()

def add_heading_1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(18)
    r.font.bold = True
    r.font.color.rgb = NAVY
    # Ensure Word treats it as Heading 1 for TOC
    p.style = doc.styles['Heading 1']
    return p

def add_heading_2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = BLUE
    p.style = doc.styles['Heading 2']
    return p

def add_heading_3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = SLATE
    p.style = doc.styles['Heading 3']
    return p

def add_paragraph(doc, text, bold_prefix=None, italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.bold = True
        r_pre.font.color.rgb = NAVY
    r = p.add_run(text)
    r.font.italic = italic
    return p

def add_bullet(doc, text, bold_prefix=None, level=0):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.bold = True
        r_pre.font.color.rgb = SLATE
    p.add_run(text)
    return p

def add_callout(doc, text, title="NOTE", callout_type="note"):
    """
    Creates a styled callout box (single-cell table) with a thick colored left border.
    Types: note (blue), tip (green), warning (red), mentor (purple).
    """
    colors = {
        "note": ("2563EB", "EFF6FF", NAVY),
        "tip": ("059669", "ECFDF5", RGBColor(6, 95, 70)),
        "warning": ("DC2626", "FEF2F2", RGBColor(153, 27, 27)),
        "mentor": ("7C3AED", "F5F3FF", RGBColor(91, 33, 182))
    }
    border_color, bg_color, title_color = colors.get(callout_type, colors["note"])

    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)

    # Set background shading and left border
    shading_xml = f'<w:shd {nsdecls("w")} w:fill="{bg_color}"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

    borders_xml = f'''
    <w:tcBorders {nsdecls("w")}>
        <w:top w:val="none"/>
        <w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color}"/>
        <w:bottom w:val="none"/>
        <w:right w:val="none"/>
    </w:tcBorders>
    '''
    cell._tc.get_or_add_tcPr().append(parse_xml(borders_xml))

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r_title = p.add_run(f"[{title.upper()}] ")
    r_title.font.bold = True
    r_title.font.size = Pt(10)
    r_title.font.color.rgb = title_color
    
    r_text = p.add_run(text)
    r_text.font.size = Pt(10)
    r_text.font.color.rgb = SLATE

    # Add a blank spacing paragraph after callout
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def add_code_block(doc, code_str, caption=None):
    """
    Creates a styled single-cell code block with monospaced font and subtle gray shading.
    """
    if caption:
        p_cap = doc.add_paragraph()
        p_cap.paragraph_format.space_before = Pt(4)
        p_cap.paragraph_format.space_after = Pt(2)
        r_cap = p_cap.add_run(f"Listing: {caption}")
        r_cap.font.bold = True
        r_cap.font.size = Pt(9.5)
        r_cap.font.color.rgb = MUTED

    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)

    shading_xml = f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>'
    cell._tc.get_or_add_tcPr().append(parse_xml(shading_xml))

    borders_xml = f'''
    <w:tcBorders {nsdecls("w")}>
        <w:top w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>
        <w:left w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>
        <w:bottom w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>
        <w:right w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>
    </w:tcBorders>
    '''
    cell._tc.get_or_add_tcPr().append(parse_xml(borders_xml))

    lines = code_str.strip().split("\n")
    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_before = Pt(3)
    p0.paragraph_format.space_after = Pt(1)
    p0.paragraph_format.line_spacing = 1.05

    for idx, line in enumerate(lines):
        p = p0 if idx == 0 else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.line_spacing = 1.05
        r = p.add_run(line)
        r.font.name = "Consolas"
        r.font.size = Pt(9.0)
        r.font.color.rgb = SLATE

    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def add_styled_table(doc, headers, rows, col_widths=None):
    """
    Creates a styled professional table with a dark navy header, zebra striped rows,
    subtle cell borders, and explicit column widths.
    """
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Format Header Row
    hdr_row = table.rows[0]
    # Set header repeat across pages
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

    for col_idx, heading in enumerate(headers):
        cell = hdr_row.cells[col_idx]
        shd_xml = f'<w:shd {nsdecls("w")} w:fill="1E3A8A"/>'
        cell._tc.get_or_add_tcPr().append(parse_xml(shd_xml))
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(str(heading))
        run.font.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = WHITE

    # Format Data Rows
    for row_idx, row_data in enumerate(rows, start=1):
        row = table.rows[row_idx]
        is_even = (row_idx % 2 == 0)
        bg_color = "F8FAFC" if is_even else "FFFFFF"

        for col_idx, val in enumerate(row_data):
            cell = row.cells[col_idx]
            shd_xml = f'<w:shd {nsdecls("w")} w:fill="{bg_color}"/>'
            cell._tc.get_or_add_tcPr().append(parse_xml(shd_xml))
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(str(val))
            run.font.size = Pt(9.0)
            run.font.color.rgb = BODY_COLOR

    # Set Column Widths if provided
    if col_widths and len(col_widths) == len(headers):
        for row in table.rows:
            for c_idx, w in enumerate(col_widths):
                row.cells[c_idx].width = Inches(w)

    # Set Borders
    borders_xml = f'''
    <w:tblBorders {nsdecls("w")}>
        <w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>
        <w:left w:val="none"/>
        <w:bottom w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>
        <w:right w:val="none"/>
        <w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>
        <w:insideV w:val="none"/>
    </w:tblBorders>
    '''
    table._tbl.tblPr.append(parse_xml(borders_xml))

    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table

def add_image_box(doc, image_path, caption, width_inches=6.0):
    if not Path(image_path).exists():
        add_callout(doc, f"Image not found at path: {image_path}", title="Image Missing", callout_type="warning")
        return

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(image_path), width=Inches(width_inches))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    r_cap = p_cap.add_run(f"Figure: {caption}")
    r_cap.font.size = Pt(9.0)
    r_cap.font.italic = True
    r_cap.font.color.rgb = MUTED
