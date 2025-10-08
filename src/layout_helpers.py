"""
Layout helpers for PDF report positioning and spacing.

Provides grid-based layout utilities for consistent positioning of elements.
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm


# ==============================================================================
# PAGE CONSTANTS (A4)
# ==============================================================================

PAGE_WIDTH, PAGE_HEIGHT = A4

# Margins
MARGIN_LEFT = 1.5 * cm
MARGIN_RIGHT = 1.5 * cm
MARGIN_TOP = 2 * cm
MARGIN_BOTTOM = 2 * cm

# Usable space
CONTENT_WIDTH = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT
CONTENT_HEIGHT = PAGE_HEIGHT - MARGIN_TOP - MARGIN_BOTTOM

# Grid system (12 columns)
GRID_COLUMNS = 12
GUTTER = 0.5 * cm
COLUMN_WIDTH = (CONTENT_WIDTH - (GRID_COLUMNS - 1) * GUTTER) / GRID_COLUMNS


# ==============================================================================
# GRID POSITIONING
# ==============================================================================

def get_column_x(column, span=1):
    """
    Get X position for a grid column.

    Args:
        column: Column number (0-11 for 12-column grid)
        span: Number of columns to span (default 1)

    Returns:
        X position in points
    """
    return MARGIN_LEFT + column * (COLUMN_WIDTH + GUTTER)


def get_column_width(span=1):
    """
    Get width for spanning multiple columns.

    Args:
        span: Number of columns to span

    Returns:
        Width in points
    """
    return span * COLUMN_WIDTH + (span - 1) * GUTTER


def get_y_from_top(offset_cm):
    """
    Get Y position measured from top of page.

    Args:
        offset_cm: Offset from top in centimeters

    Returns:
        Y position in points
    """
    return PAGE_HEIGHT - MARGIN_TOP - (offset_cm * cm)


def get_y_from_bottom(offset_cm):
    """
    Get Y position measured from bottom of page.

    Args:
        offset_cm: Offset from bottom in centimeters

    Returns:
        Y position in points
    """
    return MARGIN_BOTTOM + (offset_cm * cm)


# ==============================================================================
# LAYOUT PRESETS
# ==============================================================================

def layout_4_columns(items, y_position, item_width=None, item_height=None, spacing=None):
    """
    Layout 4 items evenly across page width (e.g., for metric cards).

    Args:
        items: List of 4 Drawing objects
        y_position: Y position for all items
        item_width: Width of each item (if None, calculated from grid)
        item_height: Height of each item
        spacing: Spacing between items (if None, uses gutter)

    Returns:
        List of tuples [(item, x, y), ...]
    """
    if item_width is None:
        item_width = get_column_width(3)  # Each card spans 3 columns

    if spacing is None:
        spacing = GUTTER

    positions = []
    total_items_width = 4 * item_width
    total_spacing = 3 * spacing
    start_x = MARGIN_LEFT + (CONTENT_WIDTH - total_items_width - total_spacing) / 2

    for i, item in enumerate(items[:4]):
        x = start_x + i * (item_width + spacing)
        positions.append((item, x, y_position))

    return positions


def layout_2_columns(left_item, right_item, y_position, left_span=6, right_span=6):
    """
    Layout 2 items side by side.

    Args:
        left_item: Left Drawing object
        right_item: Right Drawing object
        y_position: Y position for both items
        left_span: Grid columns for left item (default 6)
        right_span: Grid columns for right item (default 6)

    Returns:
        List of tuples [(left_item, x, y), (right_item, x, y)]
    """
    left_x = get_column_x(0)
    right_x = get_column_x(left_span, right_span)

    return [
        (left_item, left_x, y_position),
        (right_item, right_x, y_position)
    ]


def center_horizontally(item_width):
    """
    Get X position to center an item horizontally.

    Args:
        item_width: Width of the item

    Returns:
        X position in points
    """
    return MARGIN_LEFT + (CONTENT_WIDTH - item_width) / 2


# ==============================================================================
# SPACING UTILITIES
# ==============================================================================

class Spacer:
    """Helper class for managing vertical spacing."""

    def __init__(self, start_y=None):
        """
        Initialize spacer.

        Args:
            start_y: Starting Y position (if None, uses top of content area)
        """
        self.current_y = start_y if start_y is not None else get_y_from_top(0)

    def advance(self, height):
        """
        Move down by specified height.

        Args:
            height: Height to advance (in points)

        Returns:
            New current_y position
        """
        self.current_y -= height
        return self.current_y

    def add_gap(self, gap_cm=1):
        """
        Add vertical gap.

        Args:
            gap_cm: Gap size in centimeters

        Returns:
            New current_y position
        """
        return self.advance(gap_cm * cm)

    def get_position(self):
        """Get current Y position."""
        return self.current_y

    def reset(self, y=None):
        """
        Reset to a new Y position.

        Args:
            y: New Y position (if None, resets to top of content area)
        """
        self.current_y = y if y is not None else get_y_from_top(0)


# ==============================================================================
# SECTION LAYOUT
# ==============================================================================

def create_section_layout(section_height_cm, padding_cm=0.5):
    """
    Create a section with defined height and padding.

    Args:
        section_height_cm: Section height in centimeters
        padding_cm: Internal padding in centimeters

    Returns:
        Dict with section dimensions
    """
    section_height = section_height_cm * cm
    padding = padding_cm * cm

    return {
        'total_height': section_height,
        'content_height': section_height - 2 * padding,
        'padding': padding,
        'inner_width': CONTENT_WIDTH - 2 * padding
    }


# ==============================================================================
# ALIGNMENT HELPERS
# ==============================================================================

def align_right(item_width):
    """
    Get X position to align item to right margin.

    Args:
        item_width: Width of the item

    Returns:
        X position in points
    """
    return PAGE_WIDTH - MARGIN_RIGHT - item_width


def align_left():
    """
    Get X position for left margin.

    Returns:
        X position in points
    """
    return MARGIN_LEFT


# ==============================================================================
# MEASUREMENT UTILITIES
# ==============================================================================

def cm_to_points(cm_value):
    """Convert centimeters to points."""
    return cm_value * cm


def points_to_cm(points_value):
    """Convert points to centimeters."""
    return points_value / cm


# ==============================================================================
# RESPONSIVE SIZING
# ==============================================================================

def scale_to_fit(item_width, item_height, max_width=None, max_height=None):
    """
    Scale dimensions to fit within constraints while maintaining aspect ratio.

    Args:
        item_width: Original width
        item_height: Original height
        max_width: Maximum width (if None, uses content width)
        max_height: Maximum height (if None, uses content height)

    Returns:
        Tuple of (new_width, new_height)
    """
    if max_width is None:
        max_width = CONTENT_WIDTH
    if max_height is None:
        max_height = CONTENT_HEIGHT

    # Calculate scale factors
    width_scale = max_width / item_width if item_width > max_width else 1
    height_scale = max_height / item_height if item_height > max_height else 1

    # Use smaller scale factor to fit both dimensions
    scale = min(width_scale, height_scale)

    return (item_width * scale, item_height * scale)
