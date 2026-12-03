from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from django.views.generic import TemplateView
from django.utils.translation import gettext_lazy as _
from .preview import with_preview
from . import landing, views
from .permissions import (
    can_view_farm, can_add_farm, can_change_farm, can_delete_farm,
    can_view_schedule, can_add_schedule, can_change_schedule, can_delete_schedule,
)

urlpatterns = [
    path('tools/', TemplateView.as_view(template_name='farm/tools_directory.html', extra_context={'title': _('Field tools')}), name='tools_directory'),
    path('calendar/', views.calendar_view, name='calendar'),
    path('', landing.landing, name='landing'),
    path('preview/<slug:page>/', landing.workspace_sample, name='workspace_sample'),
    path('dashboard/', with_preview(can_view_farm(views.dashboard), 'dashboard'), name='dashboard'),
    path('register/', views.register, name='register'),
    path('login/', LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('farms/', with_preview(can_view_farm(views.FarmListView.as_view()), 'farm_list'), name='farm_list'),
    path('farms/create/', can_add_farm(views.FarmCreateView.as_view()), name='farm_create'),
    path('farms/trash/', can_view_farm(views.farm_trash), name='farm_trash'),
    path('farms/<int:pk>/', can_view_farm(views.FarmDetailView.as_view()), name='farm_detail'),
    path('farms/<int:pk>/update/', can_change_farm(views.FarmUpdateView.as_view()), name='farm_update'),
    path('farms/<int:pk>/delete/', can_delete_farm(views.FarmDeleteView.as_view()), name='farm_delete'),
    path('farms/<int:pk>/restore/', can_change_farm(views.farm_restore), name='farm_restore'),
    path('farms/<int:pk>/destroy/', can_delete_farm(views.farm_destroy), name='farm_destroy'),
    path('irrigation/calculator/', with_preview(can_view_farm(views.calculator), 'calculator'), name='calculator'),
    path('schedules/', with_preview(can_view_schedule(views.ScheduleListView.as_view()), 'schedule_list'), name='schedule_list'),
    path('schedules/create/', can_add_schedule(views.ScheduleCreateView.as_view()), name='schedule_create'),
    path('schedules/<int:pk>/update/', can_change_schedule(views.ScheduleUpdateView.as_view()), name='schedule_update'),
    path('schedules/<int:pk>/delete/', can_delete_schedule(views.ScheduleDeleteView.as_view()), name='schedule_delete'),
    path('schedules/<int:pk>/done/', can_change_schedule(views.schedule_done), name='schedule_done'),
    path('history/', with_preview(can_view_schedule(views.HistoryView.as_view()), 'history'), name='history'),
    path('statistics/', with_preview(can_view_schedule(views.statistics), 'statistics'), name='statistics'),
    path('settings/', can_view_farm(views.SettingsView.as_view()), name='settings'),
]

from . import field_views as field
urlpatterns += [
    path('fields/weather/', field.weather, name='field_weather'),
    path('fields/expenses/', field.expenses, name='expenses'),
    path('fields/expenses/<int:pk>/', field.expenses, name='edit_expense'),
    path('fields/expenses/<int:pk>/delete/', field.delete_expense, name='delete_expense'),
    path('fields/reports/', field.reports, name='reports'),
    path('fields/notifications/', field.notices, name='notices'),
    path('fields/notifications/<int:pk>/<slug:action>/', field.notice_action, name='notice_action'),
    path('dashboard/metrics/', field.dashboard_metrics, name='dashboard_metrics'),
]
