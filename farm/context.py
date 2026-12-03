from django.utils.translation import gettext_lazy as _


PAGE_TITLES = {
    'dashboard': _('Dashboard'),
    'farm_list': _('My Farms'),
    'farm_create': _('Add Farm'),
    'farm_detail': _('Farm'),
    'farm_update': _('Edit farm'),
    'farm_delete': _('Move to trash'),
    'farm_trash': _('Trash'),
    'calculator': _('Irrigation calculator'),
    'schedule_list': _('Upcoming irrigation'),
    'schedule_create': _('New schedule'),
    'schedule_update': _('Edit schedule'),
    'schedule_delete': _('Delete schedule'),
    'history': _('Irrigation history'),
    'statistics': _('Statistics'),
    'settings': _('Settings'),
}


def navigation(request):
    match = request.resolver_match
    return {'page_title': PAGE_TITLES.get(match.url_name) if match else None}


def field_navigation(request):
    from .models import Notice, IrrigationSchedule
    from .field_services import notify
    from django.utils import timezone
    links = [('field_weather','Weather intelligence','sun'),
             ('expenses','Expenses','chart-no-axes-combined'),
             ('reports','Farm reports','calendar-days'),
             ('notices','Notifications','history')]
    count = 0
    if request.user.is_authenticated:
        due = IrrigationSchedule.objects.filter(farm__owner=request.user,farm__is_deleted=False,status='planned',date__lte=timezone.localdate()).select_related('farm')
        known = set(Notice.objects.filter(owner=request.user,event__startswith='due:').values_list('event',flat=True))
        for task in due:
            key = f'due:{task.pk}:{task.date}'
            if key not in known:
                notify(request.user,key,'Irrigation due',f'{task.farm.name} · {task.date}')
        count = Notice.objects.filter(owner=request.user,read=False,dismissed=False).count()
    return {'field_links':links,'unread':count}
