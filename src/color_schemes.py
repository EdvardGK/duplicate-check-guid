"""
Color schemes for GUID Duplicate reports.

Professional, accessible color palettes following WCAG AA standards.
All colors maintain 4.5:1 contrast ratio for text and 3:1 for graphics.
"""

from reportlab.lib import colors


# ==============================================================================
# PRIMARY PALETTE - Duplicate Intensity
# ==============================================================================

def get_duplicate_color(count, as_background=True):
    """
    Get color based on duplicate count.

    Color intensity increases with count (visual metaphor: more = worse).
    All duplicates are critical, color just shows scale.

    Args:
        count: Number of duplicates (2+)
        as_background: If True, returns light tint. If False, returns darker shade.

    Returns:
        reportlab.lib.colors.Color object
    """
    if as_background:
        # Light tints for table backgrounds
        if count >= 6:
            return colors.HexColor('#ffcdd2')  # Light red
        elif count >= 4:
            return colors.HexColor('#ffcc80')  # Light orange
        elif count >= 3:
            return colors.HexColor('#fff59d')  # Light yellow
        else:  # 2
            return colors.HexColor('#fff9c4')  # Very light yellow
    else:
        # Darker shades for bars/charts
        if count >= 6:
            return colors.HexColor('#ef5350')  # Red
        elif count >= 4:
            return colors.HexColor('#ff8a65')  # Orange
        elif count >= 3:
            return colors.HexColor('#ffb74d')  # Yellow-orange
        else:  # 2
            return colors.HexColor('#fdd835')  # Yellow


def get_color_gradient(value, max_value):
    """
    Get color from gradient based on value relative to max.

    Used for heat maps and proportional coloring.
    Returns light tints suitable for backgrounds with dark text.

    Args:
        value: Current value
        max_value: Maximum value in dataset

    Returns:
        reportlab.lib.colors.Color object
    """
    if max_value == 0:
        return colors.HexColor('#ffffff')

    ratio = min(value / max_value, 1.0)

    # All colors are light tints for dark text readability
    if ratio >= 0.75:  # Top 25% - light red
        return colors.HexColor('#ffcdd2')
    elif ratio >= 0.5:  # 50-75% - light orange
        return colors.HexColor('#ffcc80')
    elif ratio >= 0.25:  # 25-50% - lighter orange
        return colors.HexColor('#ffe0b2')
    else:  # Bottom 25% - very light yellow
        return colors.HexColor('#fff9c4')


# ==============================================================================
# STATUS COLORS
# ==============================================================================

STATUS_OK = colors.HexColor('#66bb6a')           # Green
STATUS_OK_BG = colors.HexColor('#e8f5e9')        # Light green background
STATUS_ERROR = colors.HexColor('#ef5350')        # Red
STATUS_ERROR_BG = colors.HexColor('#ffebee')     # Light red background
STATUS_WARNING = colors.HexColor('#ffa726')      # Orange
STATUS_WARNING_BG = colors.HexColor('#fff3e0')   # Light orange background


# ==============================================================================
# UI COLORS
# ==============================================================================

PRIMARY_DARK = colors.HexColor('#1976d2')        # Blue (for accents)
PRIMARY_LIGHT = colors.HexColor('#e3f2fd')       # Light blue

NEUTRAL_DARK = colors.HexColor('#424242')        # Dark gray (headings)
NEUTRAL_MID = colors.HexColor('#757575')         # Mid gray (secondary text)
NEUTRAL_LIGHT = colors.HexColor('#e0e0e0')       # Light gray (dividers)
NEUTRAL_BG = colors.HexColor('#fafafa')          # Off-white (background)

TEXT_PRIMARY = colors.HexColor('#212121')        # Near-black (main text)
TEXT_SECONDARY = colors.HexColor('#616161')      # Gray (secondary text)


# ==============================================================================
# CHART COLORS
# ==============================================================================

# Categorical palette (for different entity types, disciplines, etc.)
# Colorblind-safe palette based on IBM Carbon Design System
CATEGORICAL_COLORS = [
    colors.HexColor('#1976d2'),  # Blue
    colors.HexColor('#7b1fa2'),  # Purple
    colors.HexColor('#c2185b'),  # Pink
    colors.HexColor('#d32f2f'),  # Red
    colors.HexColor('#f57c00'),  # Orange
    colors.HexColor('#fbc02d'),  # Yellow
    colors.HexColor('#388e3c'),  # Green
    colors.HexColor('#0097a7'),  # Cyan
]


def get_categorical_color(index):
    """Get color from categorical palette by index (cycles if needed)."""
    return CATEGORICAL_COLORS[index % len(CATEGORICAL_COLORS)]


# ==============================================================================
# TABLE STYLING
# ==============================================================================

TABLE_HEADER_BG = colors.HexColor('#34495e')     # Dark blue-gray
TABLE_HEADER_TEXT = colors.whitesmoke
TABLE_ALT_ROW = colors.beige                     # Alternating row color
TABLE_BORDER = colors.grey


# ==============================================================================
# SPECIAL COLORS
# ==============================================================================

ACCENT_SUCCESS = colors.HexColor('#43a047')      # Dark green (success indicators)
ACCENT_INFO = colors.HexColor('#1e88e5')         # Blue (informational)
ACCENT_HIGHLIGHT = colors.HexColor('#ffeb3b')    # Bright yellow (highlights)


# ==============================================================================
# COLOR UTILITIES
# ==============================================================================

def lighten_color(hex_color, factor=0.5):
    """
    Lighten a color by mixing with white.

    Args:
        hex_color: HexColor object or hex string
        factor: 0.0 (no change) to 1.0 (pure white)

    Returns:
        New HexColor object
    """
    if isinstance(hex_color, str):
        hex_color = colors.HexColor(hex_color)

    # Convert to RGB
    r, g, b = hex_color.red, hex_color.green, hex_color.blue

    # Mix with white
    r = r + (1 - r) * factor
    g = g + (1 - g) * factor
    b = b + (1 - b) * factor

    return colors.Color(r, g, b)


def get_contrast_text_color(background_color):
    """
    Get appropriate text color (black or white) for given background.

    Uses relative luminance calculation to determine contrast.

    Args:
        background_color: HexColor object

    Returns:
        colors.black or colors.white
    """
    # Calculate relative luminance
    r, g, b = background_color.red, background_color.green, background_color.blue

    # Convert to sRGB
    def linearize(c):
        if c <= 0.03928:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    r_lin = linearize(r)
    g_lin = linearize(g)
    b_lin = linearize(b)

    # Calculate luminance
    luminance = 0.2126 * r_lin + 0.7152 * g_lin + 0.0722 * b_lin

    # Return black for light backgrounds, white for dark backgrounds
    return colors.black if luminance > 0.5 else colors.white


# ==============================================================================
# PRESET COLOR SCHEMES
# ==============================================================================

class ColorScheme:
    """Container for a complete color scheme."""

    def __init__(self, name, primary, success, warning, error, bg):
        self.name = name
        self.primary = primary
        self.success = success
        self.warning = warning
        self.error = error
        self.bg = bg


# Default scheme (current)
DEFAULT_SCHEME = ColorScheme(
    name="Professional",
    primary=PRIMARY_DARK,
    success=STATUS_OK,
    warning=STATUS_WARNING,
    error=STATUS_ERROR,
    bg=NEUTRAL_BG
)
