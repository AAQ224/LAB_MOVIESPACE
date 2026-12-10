from django import template
from ..review_text import DEMO_PREFIX


register = template.Library()


@register.filter
def is_demo_review(text):
    return bool(DEMO_PREFIX.match(text))


@register.filter
def review_body(text):
    return DEMO_PREFIX.sub("", text, count=1)
