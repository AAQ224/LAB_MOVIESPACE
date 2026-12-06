import re

from django import template


register = template.Library()
DEMO_PREFIX = re.compile(r"^\[Demo review \d+\]\s+")


@register.filter
def is_demo_review(text):
    return bool(DEMO_PREFIX.match(text))


@register.filter
def review_body(text):
    return DEMO_PREFIX.sub("", text, count=1)
