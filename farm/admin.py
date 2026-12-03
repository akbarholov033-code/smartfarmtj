from django.contrib import admin

from .field_forms import ExpenseForm
from .forms import FarmForm, ScheduleForm
from .models import Expense, Farm, IrrigationSchedule, Notice


@admin.register(Farm)
class FarmAdmin(admin.ModelAdmin):
    form = FarmForm
    list_display = ['name', 'owner', 'crop', 'region', 'area_m2', 'is_deleted']
    list_filter = ['crop', 'region', 'is_deleted']
    search_fields = ['name', 'owner__username']
    list_editable = ['is_deleted']
    ordering = ['name']
    list_per_page = 25
    readonly_fields = ['created_at', 'deleted_at']
    fieldsets = [
        (None, {'fields': ['owner', 'name', 'area_m2', 'crop', 'region']}),
        (
            'Conditions',
            {'fields': ['soil_moisture', 'temperature', 'rainfall_mm', 'latitude', 'longitude']},
        ),
        ('Record', {'fields': ['is_deleted', 'deleted_at', 'created_at']}),
    ]


@admin.register(IrrigationSchedule)
class IrrigationScheduleAdmin(admin.ModelAdmin):
    form = ScheduleForm
    list_display = ['farm', 'date', 'time', 'water_liters', 'status']
    list_filter = ['status', 'date', 'method']
    search_fields = ['farm__name', 'note']
    list_editable = ['status']
    ordering = ['-date', '-time']
    list_per_page = 25
    readonly_fields = ['planned_liters', 'completed_on', 'created_at']
    fields = [
        'farm',
        'date',
        'time',
        'status',
        'method',
        'duration_minutes',
        'water_liters',
        'planned_liters',
        'note',
        'completed_on',
        'created_at',
    ]


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    form = ExpenseForm
    list_display = ['farm', 'date', 'category', 'amount']
    list_filter = ['category', 'date']
    search_fields = ['farm__name', 'note']
    list_select_related = ['farm']


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ['owner', 'title', 'created', 'read', 'dismissed']
    list_filter = ['read', 'dismissed']
    search_fields = ['owner__username', 'title', 'detail']
    readonly_fields = ['owner', 'event', 'title', 'detail', 'created']

    def has_add_permission(self, request):
        return False


admin.site.site_header = 'SmartFarm TJ administration'
