"""
Generate High-Resolution Architecture, Workflow, and Model Comparison Charts for InfraScan Documentation
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from pathlib import Path

OUT_DIR = Path(r"D:\InfraScan\docs\diagnostics")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 1. System Architecture Diagram
def generate_system_architecture_chart():
    fig, ax = plt.subplots(figsize=(12, 7), dpi=300)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.axis('off')

    # Title
    ax.text(6, 7.6, "InfraScan System Architecture (Multi-Tier Decoupled Architecture)", 
            fontsize=16, fontweight='bold', ha='center', color='#0F172A')

    # Tier 1: Presentation Layer
    p1 = patches.FancyBboxPatch((0.5, 5.0), 3.2, 2.0, boxstyle="round,pad=0.2", ec="#2563EB", fc="#EFF6FF", lw=2)
    ax.add_patch(p1)
    ax.text(2.1, 6.7, "Presentation Tier\n(React 19 + TypeScript)", fontsize=11, fontweight='bold', ha='center', color='#1E40AF')
    ax.text(2.1, 5.7, "• Responsive UI (Tailwind v4)\n• 5 Role-Specific Dashboards\n• Interactive Leaflet Asset Maps\n• Real-Time Defect Visualizer\n• Model Evaluation Registry", 
            fontsize=8.5, ha='center', color='#1E293B')

    # Tier 2: Application Gateway
    p2 = patches.FancyBboxPatch((4.4, 5.0), 3.2, 2.0, boxstyle="round,pad=0.2", ec="#059669", fc="#ECFDF5", lw=2)
    ax.add_patch(p2)
    ax.text(6.0, 6.7, "Application Gateway\n(FastAPI + Python 3.13)", fontsize=11, fontweight='bold', ha='center', color='#065F46')
    ax.text(6.0, 5.7, "• Asynchronous REST API\n• JWT Bearer Authentication\n• Role-Based Access Control\n• Asset & Inspection Endpoints\n• Multipart Upload Handling", 
            fontsize=8.5, ha='center', color='#1E293B')

    # Tier 3: AI Inference Core
    p3 = patches.FancyBboxPatch((8.3, 5.0), 3.2, 2.0, boxstyle="round,pad=0.2", ec="#7C3AED", fc="#F5F3FF", lw=2)
    ax.add_patch(p3)
    ax.text(9.9, 6.7, "AI Inference Core\n(PyTorch + Ultralytics)", fontsize=11, fontweight='bold', ha='center', color='#5B21B6')
    ax.text(9.9, 5.7, "• Image Quality Assessment\n• Preprocessing & CLAHE\n• SDNET2018 Classifier (CNN)\n• CrackSeg Segmenter (U-Net)\n• RDD2022 Detector (YOLOv8)", 
            fontsize=8.5, ha='center', color='#1E293B')

    # Tier 4: Data Layer
    p4 = patches.FancyBboxPatch((2.0, 1.2), 3.8, 2.2, boxstyle="round,pad=0.2", ec="#D97706", fc="#FFFBEB", lw=2)
    ax.add_patch(p4)
    ax.text(3.9, 3.0, "Relational Persistence\n(SQLite + SQLAlchemy ORM)", fontsize=11, fontweight='bold', ha='center', color='#92400E')
    ax.text(3.9, 2.0, "• 12 Normalized Relational Tables\n• 30 Pre-Seeded User Accounts\n• 29 Infrastructure Assets\n• 42 Historical Inspections\n• Defect Measurements & Findings", 
            fontsize=8.5, ha='center', color='#1E293B')

    # Tier 5: Storage & Media
    p5 = patches.FancyBboxPatch((6.2, 1.2), 3.8, 2.2, boxstyle="round,pad=0.2", ec="#475569", fc="#F8FAFC", lw=2)
    ax.add_patch(p5)
    ax.text(8.1, 3.0, "Physical Storage Layer\n(File System & Checkpoints)", fontsize=11, fontweight='bold', ha='center', color='#1E293B')
    ax.text(8.1, 2.0, "• uploads/images (Raw Captures)\n• uploads/processed (Enhanced)\n• uploads/masks (Binary Masks)\n• weights/*.pth & *.pt Checkpoints\n• reports/ & manifests/ Audits", 
            fontsize=8.5, ha='center', color='#1E293B')

    # Connectors
    def draw_arrow(x1, y1, x2, y2, label=""):
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="<->", color="#334155", lw=1.5, shrinkA=5, shrinkB=5))
        if label:
            ax.text((x1 + x2)/2, (y1 + y2)/2 + 0.15, label, fontsize=8, ha='center', color='#475569', fontweight='bold')

    draw_arrow(3.7, 6.0, 4.4, 6.0, "JSON / HTTP")
    draw_arrow(7.6, 6.0, 8.3, 6.0, "In-Memory")
    draw_arrow(5.5, 5.0, 4.5, 3.4, "SQLAlchemy")
    draw_arrow(6.5, 5.0, 7.5, 3.4, "I/O Disk")
    draw_arrow(9.5, 5.0, 8.5, 3.4, "Artifacts")

    plt.tight_layout()
    chart_path = OUT_DIR / "system_architecture_chart.png"
    plt.savefig(str(chart_path), dpi=300)
    plt.close()
    print(f"[SAVED] {chart_path}")


# 2. End-to-End Workflow Diagram
def generate_pipeline_workflow_chart():
    fig, ax = plt.subplots(figsize=(14, 4.5), dpi=300)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 5)
    ax.axis('off')

    ax.text(7, 4.5, "InfraScan End-to-End Inspection & AI Quantification Pipeline", 
            fontsize=15, fontweight='bold', ha='center', color='#0F172A')

    stages = [
        ("1. Image Capture", "Mobile / Drone\nRaw Image (JPEG/PNG)", "#1E40AF", "#DBEAFE"),
        ("2. Quality Gating", "Blur, Light, Contrast\nLaplacian Variance > 40", "#B45309", "#FEF3C7"),
        ("3. Preprocessing", "Bilateral Denoise +\nCLAHE Enhancement", "#047857", "#D1FAE5"),
        ("4. AI Inference", "CNN Classifier +\nU-Net + YOLOv8", "#6D28D9", "#EDE9FE"),
        ("5. Geometry Extraction", "Skeleton Length +\nDistance-Transform Width", "#0369A1", "#E0F2FE"),
        ("6. Calibration & Severity", "Physical mm Conversion +\nACI-224R Severity Class", "#BE123C", "#FFE4E6"),
        ("7. Persistence & Report", "SQLite Records +\nInteractive UI & PDF", "#334155", "#F1F5F9")
    ]

    box_w = 1.65
    box_h = 2.4
    spacing = 0.28
    start_x = 0.4
    y = 1.0

    for i, (title, desc, ec, fc) in enumerate(stages):
        x = start_x + i * (box_w + spacing)
        p = patches.FancyBboxPatch((x, y), box_w, box_h, boxstyle="round,pad=0.15", ec=ec, fc=fc, lw=2)
        ax.add_patch(p)
        ax.text(x + box_w/2, y + 1.85, title, fontsize=9.5, fontweight='bold', ha='center', color=ec)
        ax.text(x + box_w/2, y + 0.95, desc, fontsize=8, ha='center', color='#1E293B')

        if i < len(stages) - 1:
            ax.annotate('', xy=(x + box_w + spacing, y + box_h/2), xytext=(x + box_w, y + box_h/2),
                        arrowprops=dict(arrowstyle="->", color="#334155", lw=2, shrinkA=2, shrinkB=2))

    plt.tight_layout()
    chart_path = OUT_DIR / "inspection_pipeline_chart.png"
    plt.savefig(str(chart_path), dpi=300)
    plt.close()
    print(f"[SAVED] {chart_path}")


# 3. Model Improvement Comparison Bar Chart
def generate_model_comparison_chart():
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=300)

    categories = ['Recall\n(Official Test)', 'mAP@50\n(Official Test)', 'mAP@50:95\n(Official Test)', 'Recall\n(Validation 500)', 'mAP@50\n(Validation 500)']
    scratch_metrics = [1.70, 0.81, 0.23, 2.08, 0.91]
    finetuned_metrics = [25.88, 16.75, 7.04, 26.96, 18.56]

    x = np.arange(len(categories))
    width = 0.35

    rects1 = ax.bar(x - width/2, scratch_metrics, width, label='Scratch Baseline (rdd2022_yolov8n_production.pt)', color='#94A3B8', edgecolor='#475569')
    rects2 = ax.bar(x + width/2, finetuned_metrics, width, label='Pretrained Fine-Tuned (rdd2022_yolov8n_v2_finetuned.pt)', color='#2563EB', edgecolor='#1E3A8A')

    ax.set_ylabel('Performance Percentage (%)', fontsize=11, fontweight='bold')
    ax.set_title('RDD2022 Road Damage Detector Performance: Scratch vs. Pretrained Transfer Learning', fontsize=13, fontweight='bold', pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontsize=10, fontweight='bold')
    ax.legend(fontsize=10, frameon=True, facecolor='#F8FAFC')
    ax.grid(axis='y', linestyle='--', alpha=0.5)
    ax.set_ylim(0, 32)

    # Attach percentage labels
    def autolabel(rects, is_bold=False):
        for rect in rects:
            height = rect.get_height()
            ax.annotate(f'{height:.2f}%',
                        xy=(rect.get_x() + rect.get_width() / 2, height),
                        xytext=(0, 3),  # 3 points vertical offset
                        textcoords="offset points",
                        ha='center', va='bottom', fontsize=9,
                        fontweight='bold' if is_bold else 'normal',
                        color='#1E3A8A' if is_bold else '#334155')

    autolabel(rects1)
    autolabel(rects2, is_bold=True)

    # Highlight multiplier gains
    gains = ["+15.2x", "+20.7x", "+30.6x", "+13.0x", "+20.4x"]
    for i, g in enumerate(gains):
        ax.text(x[i] + width/2, finetuned_metrics[i] + 2.5, g, ha='center', fontsize=9.5, fontweight='bold', color='#DC2626')

    plt.tight_layout()
    chart_path = OUT_DIR / "model_comparison_chart.png"
    plt.savefig(str(chart_path), dpi=300)
    plt.close()
    print(f"[SAVED] {chart_path}")

if __name__ == "__main__":
    generate_system_architecture_chart()
    generate_pipeline_workflow_chart()
    generate_model_comparison_chart()
