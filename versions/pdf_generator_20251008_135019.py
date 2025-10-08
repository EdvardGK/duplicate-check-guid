"""
PDF Report Generator for Duplicate GUIDs.

Generates professional Norwegian-language PDF reports.
"""

from pathlib import Path
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak


def get_severity_color(count):
    """Return background color based on duplicate count."""
    if count >= 6:
        return colors.Color(1, 0.9, 0.9)  # Light red
    elif count >= 4:
        return colors.Color(1, 0.95, 0.8)  # Light orange
    else:
        return colors.Color(1, 1, 0.9)  # Light yellow


def generate_pdf_report(result, output_file):
    """
    Generate a PDF report for duplicate GUIDs.

    Args:
        result: Result dictionary from duplicate check
        output_file: File path or BytesIO object for output
    """
    if result is None or not result['duplicates']:
        return

    # Create PDF document
    doc = SimpleDocTemplate(
        output_file,
        pagesize=A4,
        rightMargin=1.5*cm,
        leftMargin=1.5*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    # Container for PDF elements
    elements = []

    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=12,
        alignment=1,  # Center
    )
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#2c3e50'),
        spaceAfter=10,
    )
    normal_style = styles['Normal']

    # ========================================
    # PAGE 1: SAMMENDRAG
    # ========================================

    # Title
    elements.append(Paragraph("Rapport: Duplikate GlobalIds", title_style))
    elements.append(Spacer(1, 0.5*cm))

    # Project info
    file_name = Path(result['file']).name if isinstance(result['file'], (str, Path)) else result['file']
    elements.append(Paragraph("<b>Prosjekt:</b> 10010 - Slemmestad", normal_style))
    elements.append(Paragraph(f"<b>Fil:</b> {file_name}", normal_style))
    elements.append(Paragraph(f"<b>Dato:</b> {datetime.now().strftime('%d.%m.%Y')}", normal_style))
    elements.append(Spacer(1, 0.5*cm))

    # Summary statistics
    elements.append(Paragraph("Sammendrag", heading_style))

    total_affected = sum(len(entities) for entities in result['duplicates'].values())

    summary_data = [
        ['Beskrivelse', 'Antall'],
        ['Totalt antall elementer', f"{result['total_entities']:,}"],
        ['Unike GlobalIds', f"{result['unique_guids']:,}"],
        ['Duplikate GlobalIds', f"{len(result['duplicates']):,}"],
        ['Berørte elementer', f"{total_affected:,}"],
    ]

    summary_table = Table(summary_data, colWidths=[12*cm, 4*cm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
    ]))

    elements.append(summary_table)
    elements.append(Spacer(1, 1*cm))

    # Severity breakdown
    elements.append(Paragraph("Alvorlighetsfordeling", heading_style))

    severity_counts = {
        'Kritisk (6+ duplikater)': sum(1 for entities in result['duplicates'].values() if len(entities) >= 6),
        'Høy (4-5 duplikater)': sum(1 for entities in result['duplicates'].values() if 4 <= len(entities) < 6),
        'Moderat (2-3 duplikater)': sum(1 for entities in result['duplicates'].values() if 2 <= len(entities) < 4),
    }

    severity_data = [['Alvorlighet', 'Antall GlobalIds']]
    for severity, count in severity_counts.items():
        if count > 0:
            severity_data.append([severity, str(count)])

    if len(severity_data) > 1:
        severity_table = Table(severity_data, colWidths=[12*cm, 4*cm])
        severity_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(severity_table)

    elements.append(PageBreak())

    # ========================================
    # PAGES 2+: DUPLIKAT-TABELL
    # ========================================

    elements.append(Paragraph("Detaljert liste over duplikater", heading_style))
    elements.append(Spacer(1, 0.3*cm))

    # Sort by number of duplicates (descending)
    sorted_duplicates = sorted(
        result['duplicates'].items(),
        key=lambda x: len(x[1]),
        reverse=True
    )

    # Create table data
    table_data = [['GlobalId', 'Ant.', 'Element-IDer', 'Type', 'Navn']]

    for guid, entities in sorted_duplicates:
        count = len(entities)

        # Collect element IDs (shortened if too many)
        element_ids = ', '.join([f"#{e['id']}" for e in entities[:8]])
        if len(entities) > 8:
            element_ids += f" ... (+{len(entities) - 8})"

        # Get type and name from first entity
        entity_type = entities[0]['type']
        entity_name = entities[0]['name'] or '-'

        # Truncate name if too long
        if len(entity_name) > 30:
            entity_name = entity_name[:27] + '...'

        table_data.append([
            guid,
            str(count),
            element_ids,
            entity_type,
            entity_name
        ])

    # Create table with appropriate column widths
    table = Table(
        table_data,
        colWidths=[4.5*cm, 1*cm, 5*cm, 3.5*cm, 3*cm],
        repeatRows=1
    )

    # Base table style
    table_style = [
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#34495e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]

    # Add color coding based on severity
    for idx, (guid, entities) in enumerate(sorted_duplicates, start=1):
        count = len(entities)
        bg_color = get_severity_color(count)
        table_style.append(('BACKGROUND', (0, idx), (-1, idx), bg_color))

    table.setStyle(TableStyle(table_style))
    elements.append(table)

    # Build PDF
    doc.build(elements)
