"""
Enhanced PDF Report Generator for Duplicate GUIDs.

Professional, visual Norwegian-language PDF reports following BI best practices.
"""

from pathlib import Path
from datetime import datetime
from collections import Counter
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, KeepTogether
from reportlab.platypus.flowables import Flowable

from . import color_schemes as cs
from . import chart_components as charts
from . import layout_helpers as layout


# ==============================================================================
# LAYOUT OPTIMIZATION CONSTANTS
# ==============================================================================

# Minimum space required after a heading before page break
MIN_SPACE_AFTER_HEADING = 3 * cm

# Minimum percentage of page height required to start a table (0.4 = 40%)
MIN_TABLE_START_PERCENTAGE = 0.4

# Maximum acceptable whitespace at bottom of page
MAX_ACCEPTABLE_WHITESPACE = 5 * cm

# If section fits in this percentage of page, wrap in KeepTogether (0.9 = 90%)
KEEP_TOGETHER_THRESHOLD = 0.9


# ==============================================================================
# MEASURED ELEMENT CLASS
# ==============================================================================

class MeasuredElement:
    """Wrapper for flowable with its measured dimensions."""

    def __init__(self, flowable, element_type='content', label=None):
        """
        Initialize measured element.

        Args:
            flowable: The ReportLab flowable object
            element_type: Type hint ('heading', 'table', 'chart', 'spacer', 'content')
            label: Optional description for debugging
        """
        self.flowable = flowable
        self.element_type = element_type
        self.label = label or element_type
        self.width = None
        self.height = None

    def measure(self, available_width, available_height):
        """
        Measure the flowable's dimensions.

        Args:
            available_width: Available width for layout
            available_height: Available height for layout

        Returns:
            Tuple of (width, height) in points
        """
        if self.width is None or self.height is None:
            self.width, self.height = self.flowable.wrap(available_width, available_height)
        return (self.width, self.height)

    def __repr__(self):
        return f"<MeasuredElement: {self.label} ({self.element_type}), h={self.height}>"


# ==============================================================================
# CUSTOM FLOWABLE FOR DRAWING OBJECTS
# ==============================================================================

class DrawingFlowable(Flowable):
    """Wrapper to use Drawing objects in Platypus flow."""

    def __init__(self, drawing):
        Flowable.__init__(self)
        self.drawing = drawing
        self.width = drawing.width
        self.height = drawing.height

    def draw(self):
        self.drawing.drawOn(self.canv, 0, 0)


# ==============================================================================
# CONTENT BUILDER - PASS 1
# ==============================================================================

def build_and_measure_content(result, styles):
    """
    Build all content elements and measure their dimensions.

    Args:
        result: Result dictionary from duplicate check
        styles: Paragraph styles

    Returns:
        Tuple of (measured_elements_list, total_height)
    """
    measured_elements = []
    file_name = Path(result['file']).name if isinstance(result['file'], (str, Path)) else result['file']
    total_affected = sum(len(entities) for entities in result['duplicates'].values())

    # ========================================
    # PAGE 1: EXECUTIVE DASHBOARD
    # ========================================

    # Title
    title = Paragraph("Rapport: Duplikate GlobalIds", styles['Title'])
    measured_elements.append(MeasuredElement(title, 'heading', 'Main title'))

    measured_elements.append(MeasuredElement(Spacer(1, 0.3*cm), 'spacer', 'Title spacer'))

    # Project info
    measured_elements.append(MeasuredElement(
        Paragraph(f"<b>Prosjekt:</b> 10010 - Slemmestad", styles['Normal']),
        'content', 'Project info'
    ))
    measured_elements.append(MeasuredElement(
        Paragraph(f"<b>Fil:</b> {file_name}", styles['Normal']),
        'content', 'File info'
    ))
    measured_elements.append(MeasuredElement(
        Paragraph(f"<b>Dato:</b> {datetime.now().strftime('%d.%m.%Y')}", styles['Normal']),
        'content', 'Date info'
    ))
    measured_elements.append(MeasuredElement(Spacer(1, 0.8*cm), 'spacer', 'Info spacer'))

    # Hero Metrics heading + cards
    measured_elements.append(MeasuredElement(
        Paragraph("Nøkkeltall", styles['Heading2']),
        'heading', 'Metrics heading'
    ))
    measured_elements.append(MeasuredElement(Spacer(1, 0.3*cm), 'spacer', 'Metrics spacer'))

    metric_cards = create_metric_cards_row(
        total_files=1,
        files_with_duplicates=1 if result['duplicates'] else 0,
        total_duplicates=len(result['duplicates']),
        total_affected=total_affected
    )
    for card in metric_cards:
        measured_elements.append(MeasuredElement(card, 'chart', 'Metric cards'))

    measured_elements.append(MeasuredElement(Spacer(1, 1*cm), 'spacer', 'Cards spacer'))

    # Priority Chart
    measured_elements.append(MeasuredElement(
        Paragraph("Topp 10 mest duplikerte GUIDs", styles['Heading2']),
        'heading', 'Chart heading'
    ))
    measured_elements.append(MeasuredElement(Spacer(1, 0.3*cm), 'spacer', 'Chart spacer'))

    top_duplicates = sorted(
        result['duplicates'].items(),
        key=lambda x: len(x[1]),
        reverse=True
    )[:10]

    if top_duplicates:
        chart_data = [(guid[:20] + '...', len(entities)) for guid, entities in top_duplicates]
        priority_chart = charts.create_horizontal_priority_chart(chart_data, width=layout.CONTENT_WIDTH)
        measured_elements.append(MeasuredElement(
            DrawingFlowable(priority_chart),
            'chart', 'Priority chart'
        ))
        measured_elements.append(MeasuredElement(Spacer(1, 1*cm), 'spacer', 'Chart bottom spacer'))

    # Quick Stats Table
    measured_elements.append(MeasuredElement(
        Paragraph("Sammendrag", styles['Heading2']),
        'heading', 'Summary heading'
    ))
    measured_elements.append(MeasuredElement(Spacer(1, 0.3*cm), 'spacer', 'Summary spacer'))

    summary_table = create_summary_table(result)
    measured_elements.append(MeasuredElement(summary_table, 'table', 'Summary table'))

    # Explicit page break after dashboard
    measured_elements.append(MeasuredElement(PageBreak(), 'pagebreak', 'Dashboard page break'))

    # ========================================
    # PAGE 2+: DETAILED ANALYSIS
    # ========================================

    measured_elements.append(MeasuredElement(
        Paragraph(f"Detaljert analyse: {file_name}", styles['Heading1']),
        'heading', 'Analysis heading'
    ))
    measured_elements.append(MeasuredElement(Spacer(1, 0.5*cm), 'spacer', 'Analysis spacer'))

    # File metrics row
    file_metrics = create_file_metrics(result)
    for metric in file_metrics:
        measured_elements.append(MeasuredElement(metric, 'chart', 'File metrics'))

    measured_elements.append(MeasuredElement(Spacer(1, 0.8*cm), 'spacer', 'Metrics bottom spacer'))

    # Entity type distribution
    entity_counts = get_entity_type_distribution(result['duplicates'])
    if entity_counts:
        measured_elements.append(MeasuredElement(
            Paragraph("Duplikater per IFC-type", styles['Heading2']),
            'heading', 'Entity distribution heading'
        ))
        measured_elements.append(MeasuredElement(Spacer(1, 0.3*cm), 'spacer', 'Entity spacer'))

        entity_chart = charts.create_entity_distribution_chart(entity_counts)
        measured_elements.append(MeasuredElement(
            DrawingFlowable(entity_chart),
            'chart', 'Entity distribution chart'
        ))
        measured_elements.append(MeasuredElement(Spacer(1, 1*cm), 'spacer', 'Entity chart spacer'))

    # Detailed table
    measured_elements.append(MeasuredElement(
        Paragraph("Alle duplikate GUIDs", styles['Heading2']),
        'heading', 'Detailed table heading'
    ))
    measured_elements.append(MeasuredElement(Spacer(1, 0.3*cm), 'spacer', 'Table heading spacer'))

    detailed_table = create_enhanced_details_table(result['duplicates'])
    measured_elements.append(MeasuredElement(detailed_table, 'table', 'Detailed duplicates table'))

    # Measure all elements
    total_height = 0
    for elem in measured_elements:
        width, height = elem.measure(layout.CONTENT_WIDTH, layout.CONTENT_HEIGHT)
        total_height += height

    return measured_elements, total_height


# ==============================================================================
# PAGE SIMULATION - PASS 2
# ==============================================================================

def simulate_page_flow(measured_elements):
    """
    Simulate page layout and identify where elements land.

    Args:
        measured_elements: List of MeasuredElement objects

    Returns:
        List of page_info dicts with structure:
        {
            'page_num': int,
            'elements': [(index, MeasuredElement, y_position)],
            'remaining_space': float (in cm),
            'issues': list of issue descriptions
        }
    """
    pages = []
    current_page = {
        'page_num': 1,
        'elements': [],
        'remaining_space': layout.CONTENT_HEIGHT,
        'issues': []
    }

    current_y = layout.CONTENT_HEIGHT

    for idx, elem in enumerate(measured_elements):
        # PageBreak forces new page
        if elem.element_type == 'pagebreak':
            # Finalize current page
            current_page['remaining_space'] = current_y
            pages.append(current_page)

            # Start new page
            current_page = {
                'page_num': len(pages) + 1,
                'elements': [],
                'remaining_space': layout.CONTENT_HEIGHT,
                'issues': []
            }
            current_y = layout.CONTENT_HEIGHT
            continue

        # Check if element fits on current page
        if elem.height > current_y:
            # Doesn't fit - finish current page and start new one
            current_page['remaining_space'] = current_y

            # Check for issues on page we're leaving
            if current_y > MAX_ACCEPTABLE_WHITESPACE:
                current_page['issues'].append(
                    f"Large whitespace at bottom: {current_y/cm:.1f}cm"
                )

            pages.append(current_page)

            # Start new page
            current_page = {
                'page_num': len(pages) + 1,
                'elements': [],
                'remaining_space': layout.CONTENT_HEIGHT,
                'issues': []
            }
            current_y = layout.CONTENT_HEIGHT

        # Add element to current page
        current_page['elements'].append((idx, elem, current_y))
        current_y -= elem.height

        # Check for problematic patterns
        if elem.element_type == 'heading' and current_y < MIN_SPACE_AFTER_HEADING:
            current_page['issues'].append(
                f"Heading '{elem.label}' has insufficient space below: {current_y/cm:.1f}cm"
            )

        if elem.element_type == 'table' and elem.height > layout.CONTENT_HEIGHT * 0.5:
            # Large table
            space_when_started = current_y + elem.height
            if space_when_started < layout.CONTENT_HEIGHT * MIN_TABLE_START_PERCENTAGE:
                current_page['issues'].append(
                    f"Large table '{elem.label}' started with insufficient space: {space_when_started/cm:.1f}cm"
                )

    # Finalize last page
    current_page['remaining_space'] = current_y
    pages.append(current_page)

    return pages


# ==============================================================================
# LAYOUT OPTIMIZATION - PASS 3
# ==============================================================================

def optimize_layout(measured_elements, pages):
    """
    Optimize layout based on page simulation results.

    Applies rules to fix identified issues:
    - Insert PageBreaks before orphaned headings
    - Wrap small sections in KeepTogether
    - Reduce spacer sizes to minimize whitespace
    - Force large tables to new pages if needed

    Args:
        measured_elements: List of MeasuredElement objects
        pages: Page simulation results from simulate_page_flow()

    Returns:
        List of optimized flowables ready for PDF building
    """
    optimized = []
    insertions = {}  # Maps element index to list of elements to insert before it

    # Analyze pages and build optimization instructions
    for page in pages:
        if not page['issues']:
            continue

        for issue in page['issues']:
            # Find the problematic elements
            for idx, elem, y_pos in page['elements']:
                # Fix orphaned headings
                if 'insufficient space below' in issue and elem.element_type == 'heading':
                    # Insert page break before this heading
                    if idx not in insertions:
                        insertions[idx] = []
                    insertions[idx].append(PageBreak())

                # Fix large tables starting with insufficient space
                if 'Large table' in issue and 'insufficient space' in issue and elem.element_type == 'table':
                    # Insert page break before the heading that precedes this table
                    # Look backwards to find the heading
                    for check_idx in range(idx - 1, max(0, idx - 5), -1):
                        if measured_elements[check_idx].element_type == 'heading':
                            if check_idx not in insertions:
                                insertions[check_idx] = []
                            # Only add if not already present
                            if not any(isinstance(item, PageBreak) for item in insertions.get(check_idx, [])):
                                insertions[check_idx].append(PageBreak())
                            break

        # Fix excessive whitespace by reducing preceding spacers
        if page['remaining_space'] > MAX_ACCEPTABLE_WHITESPACE:
            # Find spacers on this page and mark them for reduction
            for idx, elem, y_pos in page['elements']:
                if elem.element_type == 'spacer':
                    # Reduce spacer size by 30%
                    elem.flowable = Spacer(1, elem.height * 0.7)
                    elem.height = elem.height * 0.7

    # Build optimized elements list with insertions
    for idx, elem in enumerate(measured_elements):
        # Insert any optimizations before this element
        if idx in insertions:
            for insertion in insertions[idx]:
                optimized.append(insertion)

        # Add the original element
        optimized.append(elem.flowable)

    return optimized


# ==============================================================================
# MAIN REPORT GENERATOR
# ==============================================================================

def generate_pdf_report(result, output_file):
    """
    Generate an enhanced visual PDF report for duplicate GUIDs.

    Uses two-pass rendering:
    1. Build and measure all content
    2. Simulate page flow and identify layout issues
    3. Optimize layout based on measurements
    4. Build final PDF with optimized content

    Args:
        result: Result dictionary from duplicate check
        output_file: File path or BytesIO object for output
    """
    if result is None or not result['duplicates']:
        return

    # Get styles
    styles = get_custom_styles()

    # PASS 1: Build and measure content
    measured_elements, total_height = build_and_measure_content(result, styles)

    # PASS 2: Simulate page flow
    pages = simulate_page_flow(measured_elements)

    # PASS 3: Optimize layout based on simulation
    optimized_elements = optimize_layout(measured_elements, pages)

    # Create PDF document
    doc = SimpleDocTemplate(
        output_file,
        pagesize=A4,
        rightMargin=layout.MARGIN_RIGHT,
        leftMargin=layout.MARGIN_LEFT,
        topMargin=layout.MARGIN_TOP,
        bottomMargin=layout.MARGIN_BOTTOM
    )

    # Build final PDF with optimized content
    doc.build(optimized_elements)


# ==============================================================================
# COMPONENT CREATORS
# ==============================================================================

def create_metric_cards_row(total_files, files_with_duplicates, total_duplicates, total_affected):
    """
    Create row of 4 metric cards.

    Returns:
        List of Flowables
    """
    card_width = layout.get_column_width(2.8)  # Slightly smaller to fit 4
    card_height = 2.5*cm

    # Card 1: Total files
    card1 = charts.create_metric_card(
        value=total_files,
        label="Filer analysert",
        width=card_width,
        height=card_height,
        icon="📁",
        color=cs.lighten_color(cs.PRIMARY_DARK, 0.9)
    )

    # Card 2: Files with duplicates
    card2_color = cs.STATUS_ERROR_BG if files_with_duplicates > 0 else cs.STATUS_OK_BG
    card2 = charts.create_metric_card(
        value=files_with_duplicates,
        label="Med duplikater",
        width=card_width,
        height=card_height,
        icon="❌",
        color=card2_color
    )

    # Card 3: Total duplicates
    card3 = charts.create_metric_card(
        value=total_duplicates,
        label="Duplikate GUIDs",
        width=card_width,
        height=card_height,
        icon="🔢",
        color=cs.STATUS_WARNING_BG
    )

    # Card 4: Total affected elements
    card4 = charts.create_metric_card(
        value=total_affected,
        label="Berørte elementer",
        width=card_width,
        height=card_height,
        icon="⚠️",
        color=cs.lighten_color(cs.STATUS_ERROR, 0.8)
    )

    # Create table to layout cards in a row
    card_table = Table(
        [[DrawingFlowable(card1), DrawingFlowable(card2), DrawingFlowable(card3), DrawingFlowable(card4)]],
        colWidths=[card_width, card_width, card_width, card_width],
        spaceBefore=0.2*cm,
        spaceAfter=0.2*cm
    )

    card_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))

    return [card_table]


def create_summary_table(result):
    """Create summary statistics table."""
    total_affected = sum(len(entities) for entities in result['duplicates'].values())

    # Count by severity
    severity_counts = {
        '6+': sum(1 for entities in result['duplicates'].values() if len(entities) >= 6),
        '4-5': sum(1 for entities in result['duplicates'].values() if 4 <= len(entities) < 6),
        '2-3': sum(1 for entities in result['duplicates'].values() if 2 <= len(entities) < 4),
    }

    data = [
        ['Beskrivelse', 'Verdi'],
        ['Totalt elementer', f"{result['total_entities']:,}"],
        ['Unike GlobalIds', f"{result['unique_guids']:,}"],
        ['Duplikate GlobalIds', f"{len(result['duplicates']):,}"],
        ['Berørte elementer', f"{total_affected:,}"],
        ['Duplikater (6+)', str(severity_counts['6+'])],
        ['Duplikater (4-5)', str(severity_counts['4-5'])],
        ['Duplikater (2-3)', str(severity_counts['2-3'])],
    ]

    table = Table(data, colWidths=[12*cm, 4*cm], repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), cs.TABLE_HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), cs.TABLE_HEADER_TEXT),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), cs.TABLE_ALT_ROW),
        ('GRID', (0, 0), (-1, -1), 0.5, cs.TABLE_BORDER),
        ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
    ]))

    return table


def create_file_metrics(result):
    """Create mini-dashboard for file details."""
    dup_count = len(result['duplicates'])
    affected = sum(len(entities) for entities in result['duplicates'].values())
    percentage = (affected / result['total_entities'] * 100) if result['total_entities'] > 0 else 0

    card_width = layout.get_column_width(4)
    card_height = 2*cm

    card1 = charts.create_metric_card(
        value=dup_count,
        label="Duplikate GUIDs",
        width=card_width,
        height=card_height,
        color=cs.get_duplicate_color(dup_count, as_background=True)
    )

    card2 = charts.create_metric_card(
        value=affected,
        label="Berørte elementer",
        width=card_width,
        height=card_height,
        color=cs.STATUS_WARNING_BG
    )

    card3 = charts.create_metric_card(
        value=f"{percentage:.1f}%",
        label="Andel berørt",
        width=card_width,
        height=card_height,
        color=cs.lighten_color(cs.STATUS_ERROR, 0.8)
    )

    # Layout in row
    metrics_table = Table(
        [[DrawingFlowable(card1), DrawingFlowable(card2), DrawingFlowable(card3)]],
        colWidths=[card_width, card_width, card_width]
    )

    metrics_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))

    return [metrics_table]


def create_enhanced_details_table(duplicates):
    """Create enhanced detailed table with color coding."""
    sorted_duplicates = sorted(
        duplicates.items(),
        key=lambda x: len(x[1]),
        reverse=True
    )

    # Get max count for color gradient
    max_count = max(len(entities) for entities in duplicates.values()) if duplicates else 1

    # Header
    data = [['GlobalId', 'Ant.', 'Element-IDer', 'Type', 'Navn']]

    for guid, entities in sorted_duplicates:
        count = len(entities)

        # Element IDs (truncate if too many)
        element_ids = ', '.join([f"#{e['id']}" for e in entities[:8]])
        if len(entities) > 8:
            element_ids += f" ... (+{len(entities) - 8})"

        # Type and name
        entity_type = entities[0]['type']
        entity_name = entities[0]['name'] or '-'

        # Truncate long names
        if len(entity_name) > 30:
            entity_name = entity_name[:27] + '...'

        data.append([
            guid,
            str(count),
            element_ids,
            entity_type,
            entity_name
        ])

    # Create table
    table = Table(
        data,
        colWidths=[4.5*cm, 1*cm, 5*cm, 3.5*cm, 3*cm],
        repeatRows=1
    )

    # Base style
    table_style = [
        ('BACKGROUND', (0, 0), (-1, 0), cs.TABLE_HEADER_BG),
        ('TEXTCOLOR', (0, 0), (-1, 0), cs.TABLE_HEADER_TEXT),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('FONTSIZE', (0, 1), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, cs.TABLE_BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]

    # Add color gradient based on count
    for idx, (guid, entities) in enumerate(sorted_duplicates, start=1):
        count = len(entities)
        bg_color = cs.get_color_gradient(count, max_count)
        table_style.append(('BACKGROUND', (0, idx), (-1, idx), bg_color))

    table.setStyle(TableStyle(table_style))

    return table


def get_entity_type_distribution(duplicates):
    """
    Get count of duplicates by entity type.

    Returns:
        Counter object with {entity_type: count}
    """
    entity_counts = Counter()

    for guid, entities in duplicates.items():
        for entity in entities:
            entity_counts[entity['type']] += 1

    return entity_counts


# ==============================================================================
# STYLES
# ==============================================================================

def get_custom_styles():
    """Get custom paragraph styles for the report."""
    styles = getSampleStyleSheet()

    # Customize existing Title style
    styles['Title'].fontSize = 20
    styles['Title'].textColor = cs.NEUTRAL_DARK
    styles['Title'].spaceAfter = 8
    styles['Title'].spaceBefore = 0
    styles['Title'].alignment = 1  # Center
    styles['Title'].fontName = 'Helvetica-Bold'

    # Customize existing Heading2 style
    styles['Heading2'].fontSize = 14
    styles['Heading2'].textColor = cs.NEUTRAL_DARK
    styles['Heading2'].spaceAfter = 6
    styles['Heading2'].spaceBefore = 12
    styles['Heading2'].fontName = 'Helvetica-Bold'

    return styles
