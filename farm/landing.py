"""Read-only public landing page and views of the existing guest workspace."""
from copy import copy
from datetime import timedelta

from django.contrib.auth.models import AnonymousUser, User
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_safe

from .irrigation import calculate
from .models import Farm, IrrigationSchedule
from .preview import with_preview


def bounded_int(value, default, low, high):
    try:
        return max(low, min(high, int(value)))
    except (ValueError, TypeError):
        return default


@require_safe
def landing(request):
    moisture = bounded_int(request.GET.get('moisture'), 45, 0, 100)
    temperature = bounded_int(request.GET.get('temperature'), 26, -10, 45)
    estimate = calculate(1000, 'grapes', moisture, temperature, 0, 7, 'drip')
    farms = Farm.objects.aggregate(total=Count('pk'), active=Count('pk', filter=Q(is_deleted=False)))
    done = IrrigationSchedule.objects.filter(status='done')
    water = done.aggregate(liters=Sum('water_liters'), sessions=Count('pk'))
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in reversed(range(7))]
    daily = dict(done.annotate(day=Coalesce('completed_on', 'date')).filter(day__range=(days[0], today))
                 .values('day').annotate(liters=Sum('water_liters')).values_list('day', 'liters'))
    peak = max(daily.values(), default=0)
    trend = [(day, daily.get(day, 0), round(100 * daily.get(day, 0) / peak) if peak else 0) for day in days]
    return render(request, 'farm/landing.html', dict(
        farms=farms, users=User.objects.count(), liters=water['liters'] or 0,
        sessions=water['sessions'], trend=trend, moisture=moisture, temperature=temperature,
        estimate=estimate, active_pct=round(100*farms['active']/farms['total']) if farms['total'] else 0))


@xframe_options_sameorigin
@require_safe
def workspace_sample(request, page):
    if page not in ('dashboard', 'calculator', 'farm_list'):
        raise Http404
    guest = copy(request)
    guest.user = AnonymousUser()
    guest.workspace_page = page
    return with_preview(None, page)(guest)
