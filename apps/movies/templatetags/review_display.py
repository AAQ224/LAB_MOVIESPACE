from django import template

from ..permissions import can_manage_review
from ..review_text import DEMO_PREFIX


register = template.Library()
register.simple_tag(can_manage_review)


@register.filter
def is_demo_review(text):
    return bool(DEMO_PREFIX.match(text))


@register.filter
def review_body(text):
    return DEMO_PREFIX.sub("", text, count=1)
