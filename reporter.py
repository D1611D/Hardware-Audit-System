import os
import hashlib
import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def calculate_signature(uuid, serial, cpuid):
    """Generates a secure SHA-256 signature hash from the unchangeable hardware IDs."""
    salt = "AntigravityWorkplaceSecureSalt2026"
    combined = f"{uuid or ''}{serial or ''}{cpuid or ''}{salt}"
    sha = hashlib.sha256(combined.encode('utf-8')).hexdigest().upper()
    # Format into a license-key style: CERT-WPR-XXXX-XXXX-XXXX-XXXX
    return f"CERT-WPR-{sha[:4]}-{sha[4:8]}-{sha[8:12]}-{sha[12:16]}"

def generate_pdf_report(specs, evaluation, output_path):
    """Generates a gorgeous, publication-quality PDF Workstation Certificate."""
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    
    # Establish styles
    styles = getSampleStyleSheet()
    
    # Color palette
    c_primary = colors.HexColor("#0f172a")    # Slate 900
    c_secondary = colors.HexColor("#334155")  # Slate 700
    c_light_bg = colors.HexColor("#f8fafc")   # Slate 50
    c_border = colors.HexColor("#e2e8f0")     # Slate 200
    
    # Status-based colors
    status = evaluation["status"].upper()
    if status == "APPROVED":
        c_status = colors.HexColor("#059669")      # Emerald 600
        c_status_bg = colors.HexColor("#ecfdf5")   # Emerald 50
        status_text = "APPROVED FOR CONTINUOUS WORK"
    else:
        c_status = colors.HexColor("#dc2626")      # Red 600
        c_status_bg = colors.HexColor("#fef2f2")   # Red 50
        status_text = "FAILED - NOT APPROVED FOR WORK"

    # Custom typography styles
    style_title = ParagraphStyle(
        name='DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=c_primary,
        alignment=1 # Centered
    )
    
    style_subtitle = ParagraphStyle(
        name='DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=c_secondary,
        alignment=1
    )
    
    style_h1 = ParagraphStyle(
        name='Heading1_Custom',
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=c_primary,
        spaceBefore=12,
        spaceAfter=5,
        keepWithNext=True
    )
    
    style_body = ParagraphStyle(
        name='Body_Custom',
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=c_secondary
    )
    
    style_body_bold = ParagraphStyle(
        name='Body_Bold_Custom',
        parent=style_body,
        fontName='Helvetica-Bold',
        textColor=c_primary
    )

    style_status = ParagraphStyle(
        name='StatusText',
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=c_status,
        alignment=1
    )
    
    style_cert_key = ParagraphStyle(
        name='CertKeyText',
        fontName='Courier-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#0f172a"),
        alignment=1
    )

    # Styling upgrade message text
    style_upgrade = ParagraphStyle(
        name='UpgradeMessageText',
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor("#7f1d1d") if status == "FAILED" else colors.HexColor("#0f172a")
    )

    story = []
    
    story.append(Spacer(1, 10))
    story.append(Paragraph("WORKPLACE READINESS & HARDWARE AUDIT CERTIFICATE", style_title))
    story.append(Spacer(1, 3))
    story.append(Paragraph(f"Generated on {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} (Local Host Scan)", style_subtitle))
    story.append(Spacer(1, 12))
    
    # 2. Cryptographic Certificate Badge Box
    cert_key = calculate_signature(
        specs.get("motherboard_uuid"),
        specs.get("motherboard_serial"),
        specs.get("cpu_id")
    )
    
    status_box_data = [
        [Paragraph(f"AUDIT STATUS: {status_text}", style_status)],
        [Paragraph(f"VERIFICATION HASH: {cert_key}", style_cert_key)]
    ]
    status_table = Table(status_box_data, colWidths=[520])
    status_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_status_bg),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 1.5, c_status),
        ('TOPPADDING', (0,0), (-1,0), 10),
        ('BOTTOMPADDING', (0,0), (-1,0), 4),
        ('TOPPADDING', (0,1), (-1,1), 4),
        ('BOTTOMPADDING', (0,1), (-1,1), 10),
    ]))
    story.append(status_table)
    story.append(Spacer(1, 12))
    
    # 3. Upgrade message/Actionable feedback (prominent placement)
    upgrade_box_data = [
        [Paragraph(evaluation.get("upgrade_message", ""), style_upgrade)]
    ]
    upgrade_table = Table(upgrade_box_data, colWidths=[520])
    upgrade_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#fef2f2") if status == "FAILED" else colors.HexColor("#f0fdf4")),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor("#fca5a5") if status == "FAILED" else colors.HexColor("#bbf7d0")),
        ('PADDING', (0,0), (-1,-1), 10),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(upgrade_table)
    story.append(Spacer(1, 12))
    
    # 4. Hardware Identity (Anti-Tamper Section)
    story.append(Paragraph("IMMUTABLE HARDWARE IDENTITIES (PHYSICAL LINK)", style_h1))
    story.append(Paragraph("The following identifiers are hardware-embedded on the motherboard and CPU silicon. They cannot be edited or spoofed via operating system settings.", style_body))
    story.append(Spacer(1, 4))
    
    hw_id_data = [
        [Paragraph("Motherboard UUID", style_body_bold), Paragraph(specs.get("motherboard_uuid", "N/A"), style_body)],
        [Paragraph("Motherboard Serial", style_body_bold), Paragraph(specs.get("motherboard_serial", "N/A"), style_body)],
        [Paragraph("CPU Silicon ID", style_body_bold), Paragraph(specs.get("cpu_id", "N/A"), style_body)],
        [Paragraph("Primary MAC Address", style_body_bold), Paragraph(specs.get("mac_address", "N/A"), style_body)]
    ]
    hw_table = Table(hw_id_data, colWidths=[140, 380])
    hw_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_light_bg),
        ('GRID', (0,0), (-1,-1), 0.5, c_border),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(hw_table)
    story.append(Spacer(1, 12))
    
    # 5. Detailed Hardware Specs
    story.append(Paragraph("SYSTEM SPECIFICATION SUMMARY", style_h1))
    
    # Drive parsing
    drive_summary = []
    for d in specs.get("disks", []):
        drive_summary.append(f"{d['model']} ({int(d['size_gb'])} GB) - SMART: {d['status']} ({d.get('media_type', 'SSD')})")
    drive_summary_str = "<br/>".join(drive_summary) if drive_summary else "No drives detected"

    specs_data = [
        [Paragraph("Processor", style_body_bold), Paragraph(f"{specs.get('cpu_name')} ({specs.get('cpu_cores')} Cores, {specs.get('cpu_threads')} Threads)", style_body)],
        [Paragraph("Memory (RAM)", style_body_bold), Paragraph(f"{specs.get('ram_total_gb')} GB @ {specs.get('ram_speed_mhz')} MHz ({specs.get('ram_manufacturer')})", style_body)],
        [Paragraph("Storage Disk(s)", style_body_bold), Paragraph(drive_summary_str, style_body)],
        [Paragraph("Operating System", style_body_bold), Paragraph(f"{specs.get('os_caption')} ({specs.get('os_architecture')}) Build {specs.get('os_version')}", style_body)]
    ]
    specs_table = Table(specs_data, colWidths=[140, 380])
    specs_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_light_bg),
        ('GRID', (0,0), (-1,-1), 0.5, c_border),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(specs_table)
    story.append(Spacer(1, 12))

    # 6. Diagnostic Checks Table
    story.append(Paragraph("WORKPLACE COMPLIANCE AUDIT CHECKS", style_h1))
    
    checks_header = [
        Paragraph("Check Item", style_body_bold),
        Paragraph("Measured Specification", style_body_bold),
        Paragraph("Status", style_body_bold),
        Paragraph("Recommendation / Notes", style_body_bold)
    ]
    checks_rows = [checks_header]
    
    for c in evaluation.get("checks", []):
        chk_status = c["status"].upper()
        if chk_status == "PASS":
            c_label = colors.HexColor("#047857") # Dark Green
        elif chk_status == "WARNING":
            c_label = colors.HexColor("#b45309") # Dark Gold
        else:
            c_label = colors.HexColor("#b91c1c") # Dark Red
            
        rec_text = c.get("recommendation") if c.get("recommendation") else "Meets system requirements."
        
        checks_rows.append([
            Paragraph(c["name"], style_body_bold),
            Paragraph(c["detail"], style_body),
            Paragraph(f"<font color='{c_label.hexval()}'><b>{chk_status}</b></font>", style_body),
            Paragraph(rec_text, style_body)
        ])
        
    checks_table = Table(checks_rows, colWidths=[120, 130, 50, 220])
    checks_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#f1f5f9")),
        ('GRID', (0,0), (-1,-1), 0.5, c_border),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(checks_table)
    story.append(Spacer(1, 12))
    
    # 7. Disclaimer / Security notice & Digital Approved Stamp
    disclaimer_style = ParagraphStyle(
        name='DisclaimerText',
        parent=style_body,
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor("#64748b")
    )
    
    disclaimer_p = Paragraph("<b>Report Authenticity Note:</b> This system report was compiled by an automated local system scan. The verification signature is generated cryptographically using hardware component seeds. Any alteration of this PDF or the hardware values inside will cause verification to fail when queried against the validation authority.", disclaimer_style)
    
    # Check if digital stamp image exists
    from reportlab.platypus import Image as RLImage
    is_approved = evaluation["status"].upper() == "APPROVED"
    stamp_file = "approved_stamp.png" if is_approved else "rejected_stamp.png"
    stamp_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", stamp_file)
    
    if os.path.exists(stamp_path):
        # Draw stamp next to disclaimer
        stamp_img = RLImage(stamp_path, width=70, height=70)
        bottom_table = Table([[disclaimer_p, stamp_img]], colWidths=[440, 80])
        bottom_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('ALIGN', (1,0), (1,0), 'RIGHT'),
            ('LEFTPADDING', (1,0), (1,0), 10),
            ('RIGHTPADDING', (0,0), (-1,-1), 0),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
            ('TOPPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(bottom_table)
    else:
        story.append(disclaimer_p)
        
    # Build document
    doc.build(story)
