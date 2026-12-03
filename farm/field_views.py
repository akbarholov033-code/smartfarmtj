from datetime import date

from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .analytics import WaterReport, bars
from .field_forms import ExpenseForm, FarmChoice, ReportForm
from .field_reports import farm_pdf
from .field_services import FarmWeather, FeedError
from .models import Expense, Farm, IrrigationSchedule, Notice
from .permissions import can_view_farm


def active_farms(user):
    return Farm.active_for(user).order_by('name')


def restrict_farm_choices(form, user):
    form.fields['farm'].queryset = active_farms(user)
    return form


def render_field_tool(request, title, **context):
    return render(request, 'farm/field_tools.html', dict(title=_(title), **context))


@can_view_farm
def weather(request):
    farms = active_farms(request.user)
    form = restrict_farm_choices(FarmChoice(request.GET or None), request.user)
    selected = None
    if form.is_valid():
        selected = form.cleaned_data['farm']
    elif not request.GET:
        selected = farms.first()
    result, error = None, None
    if selected:
        form.initial['farm'] = selected
        try:
            result = FarmWeather.forecast(selected)
        except FeedError:
            error = _('Forecast unavailable. Check your connection and retry.')
    return render_field_tool(
        request,
        'Weather intelligence',
        form=form,
        forecast=result,
        selected=selected,
        error=error,
        mode='weather',
        get=True,
    )


@can_view_farm
def expenses(request, pk=None):
    expense = get_object_or_404(Expense, pk=pk, farm__owner=request.user) if pk else None
    form = restrict_farm_choices(ExpenseForm(request.POST or None, instance=expense), request.user)
    if expense:
        form.fields['farm'].queryset = Farm.objects.filter(owner=request.user)
    if form.is_valid():
        saved_expense = form.save()
        return redirect(reverse('expenses') + '?month=' + saved_expense.date.strftime('%Y-%m'))
    try:
        month = date.fromisoformat(request.GET.get('month', '') + '-01')
    except ValueError:
        month = timezone.localdate().replace(day=1)
    all_expenses = Expense.objects.filter(farm__owner=request.user)
    monthly_expenses = all_expenses.filter(date__year=month.year, date__month=month.month)
    categories = dict(Expense.CATEGORIES)
    totals = {
        str(categories[r['category']]): r['total']
        for r in monthly_expenses.values('category').order_by().annotate(total=Sum('amount'))
    }
    return render_field_tool(
        request,
        'Expenses',
        mode='expenses',
        form=form,
        records=monthly_expenses.select_related('farm'),
        month=month,
        chart=bars(totals),
        month_total=sum(totals.values()),
        total=all_expenses.aggregate(v=Sum('amount'))['v'] or 0,
    )


@can_view_farm
@require_POST
def delete_expense(request, pk):
    get_object_or_404(Expense, pk=pk, farm__owner=request.user).delete()
    return redirect('expenses')


@can_view_farm
def reports(request):
    today = timezone.localdate()
    form = restrict_farm_choices(
        ReportForm(request.GET or None, initial={'start': today.replace(day=1), 'end': today}),
        request.user,
    )
    if form.is_valid():
        return farm_pdf(**form.cleaned_data)
    return render_field_tool(request, 'Farm reports', mode='reports', form=form, get=True)


@login_required
def notices(request):
    return render_field_tool(
        request,
        'Notifications',
        mode='notices',
        records=Notice.objects.filter(owner=request.user, dismissed=False),
    )


@login_required
@require_POST
def notice_action(request, pk, action):
    item = get_object_or_404(Notice, pk=pk, owner=request.user)
    if action == 'read':
        item.read = True
        item.save(update_fields=['read'])
    elif action == 'delete':
        item.dismissed = True
        item.save(update_fields=['dismissed'])
    else:
        raise Http404
    return redirect('notices')


def indicators(user):
    farms = active_farms(user)

    tasks = IrrigationSchedule.objects.filter(farm__in=farms)
    done = tasks.filter(status='done')
    count = tasks.count()
    comparable = done.filter(planned_liters__isnull=False).aggregate(
        plan=Sum('planned_liters'), actual=Sum('water_liters')
    )
    crops = farms.values('crop').order_by('crop').annotate(area=Sum('area_m2'))
    labels = dict(Farm.CROP_CHOICES)
    distribution = [(str(labels[row['crop']]), row['area']) for row in crops]
    return dict(
        total_area=sum(a for _, a in distribution),
        distribution=distribution,
        rate=round(done.count() * 100 / count) if count else None,
        actual=comparable['actual'],
        plan=comparable['plan'],
    )


@can_view_farm
def dashboard_metrics(request):

    info = WaterReport(request.user).summary()
    return render(
        request,
        'farm/field_metrics.html',
        dict(
            **indicators(request.user),
            daily=info['daily'],
            monthly=info['by_month'],
            farm_rows=info['by_farm'],
            water=info['total_water'],
            saved=info['saved'],
            active_farms=info['farm_count'],
        ),
    )
