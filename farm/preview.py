from datetime import time, timedelta
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render
from django.utils import timezone
from django.utils.translation import gettext as _

from .models import Farm, IrrigationSchedule


def with_preview(protected_view, page):
    """Serve guests illustrative records built in memory."""
    @wraps(protected_view)
    def view(request, *args, **kwargs):
        if request.user.is_authenticated:
            return protected_view(request, *args, **kwargs)
        report_download = page == 'statistics' and request.GET.get('format') == 'csv'
        if report_download or request.method not in ('GET', 'HEAD') or (page == 'calculator' and request.GET):
            return redirect_to_login(request.get_full_path())
        today = timezone.localdate()
        field = Farm(name=_('Orchard in Sughd'), area_m2=1200, crop='grapes',
                     region='sughd', soil_moisture=55)
        recent = IrrigationSchedule(farm=field, date=today, time=time(6),
                                    water_liters=360, status='done')
        planned = IrrigationSchedule(farm=field, date=today + timedelta(days=1),
                                     time=time(6), water_liters=360, status='planned')
        query = request.GET.get('q', '')
        context = dict(preview=True, farm_count=1, total_area=1200, total_water=360,
                       schedule_count=2, recent=[planned, recent], avg_water=360, drip_saving=120,
                       by_farm=[dict(name=field.name, liters=360, percent=100)],
                       by_month=[dict(name=today.strftime('%Y-%m'), liters=360, percent=100)],
                       schedules=[recent] if page == 'history' else [planned],
                       farms=[field] if query.casefold() in field.name.casefold() else [], q=query)
        if page in ('dashboard', 'statistics'):
            from .analytics import WaterReport
            # Anonymous visitors see the real layout with an empty, private workspace.
            context.update(WaterReport(None).summary(), total_area=0, recent=[])
        return render(request, 'farm/' + page + '.html', context)
    return view
