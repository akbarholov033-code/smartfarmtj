from django import template
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.translation import gettext

register = template.Library()
PAGE_NAMES = {
    'dashboard': 'Dashboard',
    'farm_list': 'My Farms',
    'farm_detail': 'Farm',
    'farm_create': 'New farm',
    'farm_update': 'Edit',
    'farm_delete': 'Move to trash',
    'farm_trash': 'Trash',
    'schedule_list': 'Upcoming irrigation',
    'schedule_create': 'New schedule',
    'schedule_update': 'Edit schedule',
    'schedule_delete': 'Delete',
    'calendar': 'Weather & Calendar',
    'history': 'Irrigation history',
    'statistics': 'Statistics',
    'calculator': 'Irrigation calculator',
    'settings': 'Settings',
}


@register.filter
def page_title(name):
    return gettext(PAGE_NAMES.get(name, name))


@register.simple_tag
def icon(name):
    return format_html(
        '<svg class="lucide" aria-hidden="true" focusable="false" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
        'stroke-linejoin="round"><use href="{}#{}"></use></svg>',
        static('farm/icons.svg'), name,
    )
