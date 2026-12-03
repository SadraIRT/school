from django import template
from django.utils.timezone import localtime
from datetime import datetime
import jdatetime
register=template.Library()

@register.filter
def fa(value):
    return str(value).translate(str.maketrans("0123456789.","۰۱۲۳۴۵۶۷۸۹٫"))

@register.filter
def jalali(value):
    if not value:
        return "—"
    if isinstance(value,datetime):
        value=localtime(value).date()
    return fa(jdatetime.date.fromgregorian(date=value).strftime("%Y/%m/%d"))
