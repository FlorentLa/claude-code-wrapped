"""Formatting shared by the booklet and its sleeve."""

import calendar
from datetime import date
from html import escape


def h(value):
    return escape(str(value), quote=True)


def number(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return h(format(value, ","))


def whole(value):
    """A count of hours as a whole number: the tenth of an hour is noise on a slide."""
    return int(value + 0.5)


def day(value):
    d = date.fromisoformat(value)
    return f"{d.day} {calendar.month_name[d.month]} {d.year}"


def month(value, short=False):
    d = date.fromisoformat(value + "-01")
    if short:
        return calendar.month_abbr[d.month]
    return f"{calendar.month_name[d.month]} {d.year}"


def percent(share):
    return f"{100 * share:,.1f}".rstrip("0").rstrip(".") + "%"

