from collections import Counter
from datetime import timedelta

from django.db.models.functions import Coalesce
from django.utils import timezone

from .irrigation import EFFICIENCY
from .models import Farm, IrrigationSchedule


def percent(part, total):
    return round(100 * part / total, 1) if total else 0


def bars(values):
    peak = max(values.values(), default=0)
    return [dict(name=k, liters=v, percent=percent(v, peak)) for k, v in values.items()]


class WaterReport:
    def __init__(self, user):
        self.farms = Farm.objects.filter(owner=user)
        self.tasks = IrrigationSchedule.objects.filter(farm__owner=user)

    def summary(self):
        today = timezone.localdate()
        week = today - timedelta(days=today.weekday())
        month = today.replace(day=1)
        days, months, methods, farms = Counter(), Counter(), Counter(), Counter()
        count = duration = timed = 0
        completed = self.tasks.filter(status='done').annotate(day=Coalesce('completed_on', 'date'))
        for date, farm, liters, method, minutes in completed.values_list(
                'day', 'farm_id', 'water_liters', 'method', 'duration_minutes'):
            days[date] += liters
            months[date.strftime('%Y-%m')] += liters
            methods[method] += liters
            farms[farm] += liters
            count += 1
            if minutes is not None:
                duration += minutes
                timed += 1
        total = sum(days.values())
        active = self.farms.filter(is_deleted=False)
        planned = self.tasks.filter(status='planned', farm__is_deleted=False)
        upcoming = planned.filter(date__gte=today).order_by('date', 'time').select_related('farm')
        registered = self.farms.count()
        saved = methods['drip'] * (EFFICIENCY['drip'] / EFFICIENCY['furrow'] - 1)
        known = sum(methods[k] for k in EFFICIENCY)
        daily = {today-timedelta(days=i): days[today-timedelta(days=i)] for i in reversed(range(7))}
        weeks = {week-timedelta(weeks=i): 0 for i in reversed(range(6))}
        for date, liters in days.items():
            start = date - timedelta(days=date.weekday())
            if start in weeks:
                weeks[start] += liters
        return dict(farm_count=active.count(), registered=registered,
                    active_pct=percent(active.count(), registered), total_water=total,
                    today_water=days[today], yesterday=days[today-timedelta(days=1)],
                    week_water=weeks[week], month_water=months.get(month.strftime('%Y-%m'), 0),
                    previous_month=months.get((month-timedelta(days=1)).strftime('%Y-%m'), 0),
                    month_pct=percent(months.get(month.strftime('%Y-%m'), 0), total),
                    completed=count, planned=planned.count(), duration=duration, timed=timed,
                    avg_water=total/count if count else 0, saved=saved,
                    saving_pct=percent(saved, methods['drip']+saved),
                    efficiency=percent(sum(methods[k]*v for k,v in EFFICIENCY.items()), known),
                    known=known, drip_saving=total*(1-EFFICIENCY['furrow']/EFFICIENCY['drip']),
                    daily=bars(daily), weekly=bars(weeks), by_month=bars(dict(sorted(months.items()))),
                    method_rows=bars({k or 'Unspecified':v for k,v in methods.items()}),
                    by_farm=[dict(name=name, liters=farms[pk], percent=percent(farms[pk],total))
                             for pk,name in self.farms.order_by('name').values_list('pk','name')],
                    upcoming=upcoming[:5])
