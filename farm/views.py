from calendar import Calendar
from datetime import date, time, timedelta
from urllib.parse import urlencode

from django.contrib.auth.models import Group, Permission, User
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .analytics import WaterReport
from .field_reports import monthly_water_csv
from .field_services import notify
from .forms import CalculatorForm, FarmForm, RegisterForm, ScheduleForm, SettingsForm
from .irrigation import calculate
from .models import Farm, IrrigationSchedule

FARMER_PERMISSIONS = [
    'view_farm',
    'add_farm',
    'change_farm',
    'delete_farm',
    'view_irrigationschedule',
    'add_irrigationschedule',
    'change_irrigationschedule',
    'delete_irrigationschedule',
]


def dashboard(request):
    report = WaterReport(request.user)
    summary = report.summary()
    summary.update(
        total_area=report.farms.filter(is_deleted=False).aggregate(Sum('area_m2'))['area_m2__sum']
        or 0,
        recent=report.tasks.select_related('farm').order_by('-created_at')[:5],
    )
    return render(request, 'farm/dashboard.html', summary)


def register(request):
    destination = request.GET.get('next', '')
    if not url_has_allowed_host_and_scheme(
        destination, {request.get_host()}, require_https=request.is_secure()
    ):
        destination = ''
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                group, _ = Group.objects.get_or_create(name='Farmers')
                permissions = Permission.objects.filter(
                    content_type__app_label='farm',
                    content_type__model__in=['farm', 'irrigationschedule'],
                    codename__in=FARMER_PERMISSIONS,
                )
                group.permissions.add(*permissions)
                user.groups.add(group)
            login_url = reverse('login')
            if destination:
                login_url += '?' + urlencode({'next': destination})
            return redirect(login_url)
    else:
        form = RegisterForm()
    return render(request, 'farm/register.html', {'form': form, 'next': destination})


class FarmListView(ListView):
    model = Farm
    template_name = 'farm/farm_list.html'
    context_object_name = 'farms'

    def get_queryset(self):
        farms = Farm.active_for(self.request.user).order_by('name')
        q = self.request.GET.get('q', '').strip()
        farms = farms.annotate(
            consumed=Sum(
                'irrigationschedule__water_liters', filter=Q(irrigationschedule__status='done')
            ),
            planned=Count('irrigationschedule', filter=Q(irrigationschedule__status='planned')),
        )
        if q:
            farms = farms.filter(name__icontains=q)
        return farms

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['q'] = self.request.GET.get('q', '')
        return context


class FarmDetailView(DetailView):
    model = Farm
    template_name = 'farm/farm_detail.html'
    context_object_name = 'farm'

    def get_queryset(self):
        return Farm.active_for(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        history = self.object.irrigationschedule_set.filter(status='done')
        context['performance'] = history.aggregate(liters=Sum('water_liters'), sessions=Count('pk'))
        context['activity'] = self.object.irrigationschedule_set.order_by('-created_at')[:8]
        return context


class FarmCreateView(CreateView):
    model = Farm
    form_class = FarmForm
    template_name = 'farm/farm_form.html'
    success_url = reverse_lazy('farm_list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class FarmUpdateView(UpdateView):
    model = Farm
    form_class = FarmForm
    template_name = 'farm/farm_form.html'
    success_url = reverse_lazy('farm_list')

    def get_queryset(self):
        return Farm.active_for(self.request.user)

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        if form.changed_data:
            notify(
                self.request.user,
                f'farm:{self.object.pk}:{timezone.now().timestamp()}',
                'Farm updated',
                form.instance.name,
            )
        return response


class FarmDeleteView(DeleteView):
    model = Farm
    template_name = 'farm/farm_confirm_delete.html'
    success_url = reverse_lazy('farm_list')

    def get_queryset(self):
        return Farm.active_for(self.request.user)

    def form_valid(self, form):
        self.object.soft_delete()
        return redirect(self.success_url)


def farm_trash(request):
    farms = Farm.objects.filter(owner=request.user, is_deleted=True).order_by('-deleted_at')
    return render(request, 'farm/farm_trash.html', {'farms': farms})


def farm_restore(request, pk):
    farm = get_object_or_404(Farm, pk=pk, owner=request.user, is_deleted=True)
    if request.method == 'POST':
        farm.restore()
    return redirect('farm_trash')


def farm_destroy(request, pk):
    farm = get_object_or_404(Farm, pk=pk, owner=request.user, is_deleted=True)
    if request.method == 'POST':
        farm.delete()
    return redirect('farm_trash')


def calculator(request):
    data = request.POST if request.method == 'POST' else request.GET
    form = CalculatorForm(data or None)
    form.fields['farm'].queryset = Farm.active_for(request.user)
    result = None
    if form.is_valid():
        farm = form.cleaned_data['farm']
        result = calculate(
            farm.area_m2,
            farm.crop,
            farm.soil_moisture,
            farm.temperature,
            farm.rainfall_mm,
            form.cleaned_data['month'],
            form.cleaned_data['method'],
            form.cleaned_data['flow_lpm'],
        )
        if request.method == 'POST' and result['interval_days'] > 0:
            IrrigationSchedule.objects.create(
                farm=farm,
                method=form.cleaned_data['method'],
                date=timezone.localdate() + timedelta(days=1),
                time=time(6, 0),
                water_liters=round(result['schedule_liters'], 1),
                status='planned',
            )
            return redirect('schedule_list')
    return render(request, 'farm/calculator.html', {'form': form, 'result': result})


class ScheduleListView(ListView):
    model = IrrigationSchedule
    template_name = 'farm/schedule_list.html'
    context_object_name = 'schedules'

    def get_queryset(self):
        return IrrigationSchedule.objects.filter(
            farm__owner=self.request.user,
            farm__is_deleted=False,
            status='planned',
            date__gte=timezone.localdate(),
        ).order_by('date', 'time')


class ScheduleFormMixin:
    """Общая форма для создания и редактирования полива."""

    model = IrrigationSchedule
    form_class = ScheduleForm
    template_name = 'farm/schedule_form.html'

    def get_form(self):
        form = super().get_form()
        form.fields['farm'].queryset = Farm.active_for(self.request.user)
        return form

    def get_success_url(self):
        schedule = self.object
        if schedule.status == 'done' or schedule.date < timezone.localdate():
            return reverse('history')
        return reverse('schedule_list')


class ScheduleCreateView(ScheduleFormMixin, CreateView):
    pass


class ScheduleUpdateView(ScheduleFormMixin, UpdateView):
    def get_queryset(self):
        return IrrigationSchedule.on_active_farms(self.request.user)


class ScheduleDeleteView(DeleteView):
    model = IrrigationSchedule
    template_name = 'farm/schedule_confirm_delete.html'
    success_url = reverse_lazy('schedule_list')

    def get_queryset(self):
        return IrrigationSchedule.on_active_farms(self.request.user)


def schedule_done(request, pk):
    schedule = get_object_or_404(
        IrrigationSchedule, pk=pk, farm__owner=request.user, farm__is_deleted=False
    )
    if request.method == 'POST':
        schedule.status = 'done'
        schedule.save(update_fields=['status'])
        if request.POST.get('from_history'):
            return redirect('history')
    return redirect('schedule_list')


class HistoryView(ListView):
    model = IrrigationSchedule
    template_name = 'farm/history.html'
    context_object_name = 'schedules'

    def get_queryset(self):
        return (
            IrrigationSchedule.objects.filter(farm__owner=self.request.user)
            .exclude(status='planned', date__gte=timezone.localdate())
            .order_by('-date', '-time')
        )


def statistics(request):
    report = WaterReport(request.user)
    if request.GET.get('format') == 'csv':
        return monthly_water_csv(report.tasks, request.GET.get('month', ''))
    return render(request, 'farm/statistics.html', report.summary())


class SettingsView(UpdateView):
    model = User
    form_class = SettingsForm
    template_name = 'farm/settings.html'
    success_url = reverse_lazy('settings')

    def get_object(self, queryset=None):
        return self.request.user


def calendar_view(request):

    today = timezone.localdate()
    try:
        month = date.fromisoformat(request.GET.get('month', '') + '-01')
        if not 2 <= month.year <= 9998:
            raise ValueError
    except ValueError:
        month = today.replace(day=1)
    dates = list(Calendar().itermonthdates(month.year, month.month))
    tasks = IrrigationSchedule.objects.none()
    if request.user.is_authenticated:
        tasks = IrrigationSchedule.on_active_farms(request.user)
    by_date = {}
    for task in (
        tasks.filter(date__range=(dates[0], dates[-1])).select_related('farm').order_by('time')
    ):
        by_date.setdefault(task.date, []).append(task)
    return render(
        request,
        'farm/calendar.html',
        dict(
            month=month,
            today=today,
            previous=month - timedelta(days=1),
            following=(month + timedelta(days=32)).replace(day=1),
            cells=[(day, by_date.get(day, [])) for day in dates],
            upcoming=tasks.filter(date__gte=today, status='planned')
            .select_related('farm')
            .order_by('date', 'time')[:5],
        ),
    )
