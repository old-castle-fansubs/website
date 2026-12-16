from django import template
from django.templatetags.static import static
from django.utils.html import format_html

register = template.Library()

# Widths of the 160 px tall initials in static/img/initials/.
INITIAL_WIDTHS = {
    "A": 138, "B": 137, "C": 145, "D": 158, "E": 151, "F": 151, "G": 156,
    "H": 138, "I": 120, "J": 109, "K": 142, "L": 157, "M": 150, "N": 115,
    "O": 162, "P": 135, "Q": 133, "R": 147, "S": 150, "T": 141, "U": 132,
    "V": 127, "W": 158, "X": 149, "Y": 123, "Z": 120,
}


@register.simple_tag
def illuminated(text):
    """Render a heading's text with its first letter as an illuminated initial.

    Text that does not start with a Latin capital is returned unchanged.
    """
    text = str(text)
    letter = text[:1].upper()
    if letter not in INITIAL_WIDTHS:
        return text
    return format_html(
        "<span class='illuminated' aria-label='{}'>"
        "<img class='initial' src='{}' width='{}' height='160' alt=''/>"
        "<span aria-hidden='true'>{}</span></span>",
        text,
        static(f"img/initials/{letter}.webp"),
        INITIAL_WIDTHS[letter],
        text[1:],
    )
