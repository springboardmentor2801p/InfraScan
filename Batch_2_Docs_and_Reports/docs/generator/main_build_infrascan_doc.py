"""
Main Build Script for InfraScan Milestone 1 & 2 Complete Implementation Documentation
Generates the comprehensive, professionally formatted Word document (.docx)
Output: C:\\Users\\kande\\Downloads\\InfraScan_doc.docx
"""

import sys
import time
from pathlib import Path

# Add generator directory to path
GEN_DIR = Path(__file__).resolve().parent
if str(GEN_DIR) not in sys.path:
    sys.path.insert(0, str(GEN_DIR))

import doc_helper
import build_chapters_1_to_2
import build_chapter_3
import build_chapter_4
import build_chapters_5_to_7
import build_chapters_8_to_11

PRIMARY_TARGET = Path(r"C:\Users\kande\Downloads\InfraScan_doc.docx")
BACKUP_TARGET = Path(r"D:\InfraScan\docs\InfraScan_doc.docx")

def build_full_documentation():
    print("=" * 80)
    print("INFRASCAN DOCUMENTATION COMPILER — MILESTONE 1 & MILESTONE 2")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Primary Output: {PRIMARY_TARGET}")
    print(f"Project Backup: {BACKUP_TARGET}")
    print("=" * 80)

    t0 = time.time()
    doc = doc_helper.setup_document()

    print("\n[1/12] Generating Title Page & Metadata...")
    doc_helper.add_title_page(doc)

    print("[2/12] Generating Table of Contents Field...")
    doc_helper.add_toc_placeholder(doc)

    print("[3/12] Compiling Chapter 1: Project Introduction & Problem Definition...")
    build_chapters_1_to_2.generate_chapter_1(doc)

    print("[4/12] Compiling Chapter 2: System Architecture & Development Environment...")
    build_chapters_1_to_2.generate_chapter_2(doc)

    print("[5/12] Compiling Chapter 3: Milestone 1 Requirements (M1.1 to M1.14)...")
    build_chapter_3.generate_chapter_3(doc)

    print("[6/12] Compiling Chapter 4: Milestone 2 Requirements (M2.1 to M2.11)...")
    build_chapter_4.generate_chapter_4(doc)

    print("[7/12] Compiling Chapter 5: RDD2022 Model Improvement Experiment...")
    build_chapters_5_to_7.generate_chapter_5(doc)

    print("[8/12] Compiling Chapter 6: End-to-End Application Workflow...")
    build_chapters_5_to_7.generate_chapter_6(doc)

    print("[9/12] Compiling Chapter 7: Testing & Verification Evidence...")
    build_chapters_5_to_7.generate_chapter_7(doc)

    print("[10/12] Compiling Chapter 8: File-by-File Implementation Reference...")
    build_chapters_8_to_11.generate_chapter_8(doc)

    print("[11/12] Compiling Chapter 9: Technical Concepts Explained Simply...")
    build_chapters_8_to_11.generate_chapter_9(doc)

    print("[12/12] Compiling Chapter 10: Viva Voce & Chapter 11 Traceability Matrix...")
    build_chapters_8_to_11.generate_chapter_10(doc)
    build_chapters_8_to_11.generate_chapter_11_and_closing(doc)

    print("\n--- Saving Document ---")
    PRIMARY_TARGET.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(PRIMARY_TARGET))
    print(f"[SAVED] Primary Target: {PRIMARY_TARGET} ({PRIMARY_TARGET.stat().st_size:,} bytes)")

    BACKUP_TARGET.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(BACKUP_TARGET))
    print(f"[SAVED] Project Backup: {BACKUP_TARGET} ({BACKUP_TARGET.stat().st_size:,} bytes)")

    duration = time.time() - t0
    
    # Calculate statistics
    total_paras = len(doc.paragraphs)
    total_tables = len(doc.tables)
    total_words = sum(len(p.text.split()) for p in doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                total_words += sum(len(p.text.split()) for p in cell.paragraphs)

    print("\n" + "=" * 80)
    print("INFRASCAN DOCUMENTATION GENERATION COMPLETE")
    print(f"Total Compilation Time: {duration:.2f} seconds")
    print(f"Total Paragraphs:       {total_paras}")
    print(f"Total Formatted Tables: {total_tables}")
    print(f"Estimated Word Count:   ~{total_words:,} words")
    print(f"File Size:              {PRIMARY_TARGET.stat().st_size / (1024*1024):.2f} MB")
    print("=" * 80)

if __name__ == "__main__":
    build_full_documentation()
