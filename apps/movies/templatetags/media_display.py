from django import template


register = template.Library()


@register.filter
def image_size(image):
    if not image:
        return None
    try:
        width, height = image.width, image.height
    except (OSError, ValueError, TypeError):
        return None
    return (width, height) if width and height else None
