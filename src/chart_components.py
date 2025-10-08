"""
Chart and visual components for GUID Duplicate reports.

Provides metric cards, charts, mini-bars, and other visual elements using ReportLab.
"""

from reportlab.lib import colors as rl_colors
from reportlab.lib.units import cm
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.pdfgen import canvas

from . import color_schemes as cs


# ==============================================================================
# METRIC CARDS
# ==============================================================================

def create_metric_card(value, label, width=4*cm, height=2.5*cm, icon=None,
                       color=None, value_color=None):
    """
    Create a KPI metric card with large number and label.

    Args:
        value: The metric value (number or string)
        label: Description label
        width: Card width
        height: Card height
        icon: Unicode icon character (e.g., '📁', '❌')
        color: Background color (HexColor). If None, uses neutral.
        value_color: Text color for value. If None, auto-determined.

    Returns:
        Drawing object
    """
    d = Drawing(width, height)

    # Background rectangle with rounded appearance (using polygon for simplicity)
    bg_color = color if color else cs.lighten_color(cs.NEUTRAL_LIGHT, 0.5)
    bg_rect = Rect(0, 0, width, height, fillColor=bg_color, strokeColor=None)
    d.add(bg_rect)

    # Border
    border = Rect(0, 0, width, height, fillColor=None,
                  strokeColor=cs.NEUTRAL_MID, strokeWidth=0.5)
    d.add(border)

    # Icon removed - no longer displaying icons

    # Value (large number) - adaptive sizing based on length
    value_str = str(value)

    # Dynamic font size based on string length to prevent overflow
    if len(value_str) <= 2:
        value_fontSize = 36
    elif len(value_str) <= 4:
        value_fontSize = 28
    elif len(value_str) <= 6:
        value_fontSize = 22
    else:
        value_fontSize = 18

    value_x = width / 2
    value_y = height / 2 + 0.2*cm  # Centered with slight upward shift

    if value_color is None:
        value_color = cs.get_contrast_text_color(bg_color)

    value_text = String(
        value_x, value_y, value_str,
        fontSize=value_fontSize,
        fontName='Helvetica-Bold',
        textAnchor='middle',
        fillColor=value_color
    )
    d.add(value_text)

    # Label (small text below) - with word wrapping for long labels
    label_y = height / 2 - 0.5*cm

    # Split label into multiple lines if too long (more than ~15 chars)
    if len(label) > 15:
        # Try to split at space
        words = label.split()
        if len(words) > 1:
            mid = len(words) // 2
            line1 = ' '.join(words[:mid])
            line2 = ' '.join(words[mid:])

            label_text1 = String(
                value_x, label_y + 0.15*cm, line1,
                fontSize=8,
                fontName='Helvetica',
                textAnchor='middle',
                fillColor=cs.TEXT_SECONDARY
            )
            label_text2 = String(
                value_x, label_y - 0.15*cm, line2,
                fontSize=8,
                fontName='Helvetica',
                textAnchor='middle',
                fillColor=cs.TEXT_SECONDARY
            )
            d.add(label_text1)
            d.add(label_text2)
        else:
            # Single long word, just use smaller font
            label_text = String(
                value_x, label_y, label,
                fontSize=7,
                fontName='Helvetica',
                textAnchor='middle',
                fillColor=cs.TEXT_SECONDARY
            )
            d.add(label_text)
    else:
        label_text = String(
            value_x, label_y, label,
            fontSize=9,
            fontName='Helvetica',
            textAnchor='middle',
            fillColor=cs.TEXT_SECONDARY
        )
        d.add(label_text)

    return d


# ==============================================================================
# HORIZONTAL BAR CHART (File Priority)
# ==============================================================================

def create_horizontal_priority_chart(file_data, width=16*cm, height=8*cm, max_bars=10):
    """
    Create horizontal bar chart showing files ranked by duplicate count.

    Args:
        file_data: List of tuples [(filename, duplicate_count), ...]
                   Should be pre-sorted by count (descending)
        width: Chart width
        height: Chart height
        max_bars: Maximum number of bars to show

    Returns:
        Drawing object
    """
    d = Drawing(width, height)

    if not file_data:
        # Empty state
        no_data_text = String(width/2, height/2, "Ingen data",
                             fontSize=12, textAnchor='middle')
        d.add(no_data_text)
        return d

    # Limit to top N files
    file_data = file_data[:max_bars]

    # Prepare data
    filenames = [f[0][:30] for f in file_data]  # Truncate long names
    counts = [f[1] for f in file_data]

    # Create chart
    bc = HorizontalBarChart()
    bc.x = 4*cm
    bc.y = 0.5*cm
    bc.width = width - 5*cm
    bc.height = height - 1*cm

    bc.data = [counts]
    bc.categoryAxis.categoryNames = filenames
    bc.categoryAxis.labels.fontSize = 8
    bc.categoryAxis.labels.fillColor = cs.TEXT_PRIMARY

    bc.valueAxis.labels.fontSize = 8
    bc.valueAxis.valueMin = 0
    bc.valueAxis.valueStep = max(1, max(counts) // 5)

    # Color bars by count (gradient)
    max_count = max(counts) if counts else 1
    bc.bars[0].fillColor = cs.get_duplicate_color(max_count, as_background=False)

    # Apply gradient coloring to individual bars
    for i, count in enumerate(counts):
        bc.bars[(0, i)].fillColor = cs.get_color_gradient(count, max_count)

    bc.bars.strokeColor = None

    d.add(bc)

    # Title
    title = String(width/2, height - 0.4*cm, "Filer sortert etter antall duplikater",
                   fontSize=11, fontName='Helvetica-Bold', textAnchor='middle')
    d.add(title)

    return d


# ==============================================================================
# VERTICAL BAR CHART (Entity Type Distribution)
# ==============================================================================

def create_entity_distribution_chart(entity_data, width=8*cm, height=6*cm):
    """
    Create vertical bar chart showing duplicates by entity type.

    Args:
        entity_data: Dict or list of tuples {entity_type: count}
        width: Chart width
        height: Chart height

    Returns:
        Drawing object
    """
    d = Drawing(width, height)

    if not entity_data:
        no_data_text = String(width/2, height/2, "Ingen data",
                             fontSize=12, textAnchor='middle')
        d.add(no_data_text)
        return d

    # Convert to list if dict
    if isinstance(entity_data, dict):
        entity_data = list(entity_data.items())

    # Sort by count descending
    entity_data = sorted(entity_data, key=lambda x: x[1], reverse=True)[:10]

    entity_names = [e[0] for e in entity_data]
    counts = [e[1] for e in entity_data]

    # Create chart
    bc = VerticalBarChart()
    bc.x = 1*cm
    bc.y = 1.5*cm
    bc.width = width - 2*cm
    bc.height = height - 2.5*cm

    bc.data = [counts]
    bc.categoryAxis.categoryNames = entity_names
    bc.categoryAxis.labels.fontSize = 7
    bc.categoryAxis.labels.angle = 45
    bc.categoryAxis.labels.fillColor = cs.TEXT_PRIMARY

    bc.valueAxis.labels.fontSize = 8
    bc.valueAxis.valueMin = 0

    # Color bars using categorical palette
    for i in range(len(counts)):
        bc.bars[(0, i)].fillColor = cs.get_categorical_color(i)

    bc.bars.strokeColor = None

    d.add(bc)

    # Title
    title = String(width/2, height - 0.4*cm, "Duplikater per IFC-type",
                   fontSize=10, fontName='Helvetica-Bold', textAnchor='middle')
    d.add(title)

    return d


# ==============================================================================
# MINI INLINE BAR (for table cells)
# ==============================================================================

def create_mini_bar(value, max_value, width=1.5*cm, height=0.3*cm):
    """
    Create a tiny bar for inline display in tables.

    Args:
        value: Current value
        max_value: Maximum value in dataset
        width: Bar width
        height: Bar height

    Returns:
        Drawing object
    """
    d = Drawing(width, height)

    if max_value == 0:
        return d

    # Background (empty bar)
    bg_rect = Rect(0, 0, width, height, fillColor=cs.NEUTRAL_LIGHT,
                   strokeColor=cs.NEUTRAL_MID, strokeWidth=0.5)
    d.add(bg_rect)

    # Filled portion
    fill_width = (value / max_value) * width
    fill_color = cs.get_color_gradient(value, max_value)
    fill_rect = Rect(0, 0, fill_width, height, fillColor=fill_color, strokeColor=None)
    d.add(fill_rect)

    # Value text (centered)
    value_text = String(width/2, height/2 - 0.05*cm, str(value),
                       fontSize=7, fontName='Helvetica-Bold',
                       textAnchor='middle', fillColor=cs.TEXT_PRIMARY)
    d.add(value_text)

    return d


# ==============================================================================
# PIE CHART (Optional - not in simplified design but available)
# ==============================================================================

def create_severity_pie_chart(critical, high, moderate, width=6*cm, height=6*cm):
    """
    Create pie chart showing distribution of duplicate counts.

    Args:
        critical: Count of GUIDs with 6+ duplicates
        high: Count of GUIDs with 4-5 duplicates
        moderate: Count of GUIDs with 2-3 duplicates
        width: Chart width
        height: Chart height

    Returns:
        Drawing object
    """
    d = Drawing(width, height)

    data = [critical, high, moderate]
    labels = [f'6+ ({critical})', f'4-5 ({high})', f'2-3 ({moderate})']

    if sum(data) == 0:
        no_data_text = String(width/2, height/2, "Ingen data",
                             fontSize=12, textAnchor='middle')
        d.add(no_data_text)
        return d

    # Create pie chart
    pie = Pie()
    pie.x = width / 2 - 2*cm
    pie.y = height / 2 - 2*cm
    pie.width = 4*cm
    pie.height = 4*cm
    pie.data = data
    pie.labels = labels
    pie.slices.strokeWidth = 0.5
    pie.slices.strokeColor = rl_colors.white

    # Color slices
    pie.slices[0].fillColor = cs.get_duplicate_color(6, as_background=False)   # Critical
    pie.slices[1].fillColor = cs.get_duplicate_color(4, as_background=False)   # High
    pie.slices[2].fillColor = cs.get_duplicate_color(2, as_background=False)   # Moderate

    d.add(pie)

    # Title
    title = String(width/2, height - 0.4*cm, "Fordeling av duplikater",
                   fontSize=10, fontName='Helvetica-Bold', textAnchor='middle')
    d.add(title)

    return d


# ==============================================================================
# STATUS INDICATOR
# ==============================================================================

def create_status_indicator(has_duplicates, size=0.5*cm):
    """
    Create a simple status indicator (checkmark or X).

    Args:
        has_duplicates: Boolean - True for error, False for OK
        size: Size of the indicator

    Returns:
        Drawing object
    """
    d = Drawing(size, size)

    if has_duplicates:
        # Red X
        color = cs.STATUS_ERROR
        # Draw X
        line1 = Line(0, 0, size, size, strokeColor=color, strokeWidth=2)
        line2 = Line(0, size, size, 0, strokeColor=color, strokeWidth=2)
        d.add(line1)
        d.add(line2)
    else:
        # Green checkmark
        color = cs.STATUS_OK
        # Draw checkmark
        check = Polygon([
            size * 0.2, size * 0.5,
            size * 0.4, size * 0.7,
            size * 0.8, size * 0.2,
            size * 0.4, size * 0.5,
        ], fillColor=color, strokeColor=None)
        d.add(check)

    return d


# ==============================================================================
# PROGRESS BAR
# ==============================================================================

def create_progress_bar(value, total, width=10*cm, height=0.8*cm, label=None):
    """
    Create a progress bar showing completion percentage.

    Args:
        value: Current value
        total: Total value
        width: Bar width
        height: Bar height
        label: Optional label to display

    Returns:
        Drawing object
    """
    d = Drawing(width, height)

    percentage = (value / total * 100) if total > 0 else 0

    # Background
    bg_rect = Rect(0, 0, width, height, fillColor=cs.NEUTRAL_LIGHT,
                   strokeColor=cs.NEUTRAL_MID, strokeWidth=1)
    d.add(bg_rect)

    # Filled portion
    fill_width = (value / total) * width if total > 0 else 0
    fill_color = cs.STATUS_ERROR if percentage < 50 else cs.STATUS_OK
    fill_rect = Rect(0, 0, fill_width, height, fillColor=fill_color, strokeColor=None)
    d.add(fill_rect)

    # Percentage text
    pct_text = String(width/2, height/2 - 0.05*cm, f"{percentage:.0f}%",
                     fontSize=10, fontName='Helvetica-Bold',
                     textAnchor='middle', fillColor=cs.TEXT_PRIMARY)
    d.add(pct_text)

    # Label (if provided)
    if label:
        label_text = String(0, height + 0.2*cm, label,
                           fontSize=9, fontName='Helvetica',
                           fillColor=cs.TEXT_SECONDARY)
        d.add(label_text)

    return d


# ==============================================================================
# DIVIDER LINE
# ==============================================================================

def create_divider(width=16*cm, color=None, thickness=0.5):
    """
    Create a horizontal divider line.

    Args:
        width: Line width
        color: Line color (defaults to neutral mid)
        thickness: Line thickness

    Returns:
        Drawing object
    """
    d = Drawing(width, 0.1*cm)

    line_color = color if color else cs.NEUTRAL_LIGHT
    line = Line(0, 0, width, 0, strokeColor=line_color, strokeWidth=thickness)
    d.add(line)

    return d
