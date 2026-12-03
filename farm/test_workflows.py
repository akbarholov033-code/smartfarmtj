from datetime import time, timedelta
from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone, translation
from .forms import ScheduleForm, SettingsForm
from .models import Expense, Farm, IrrigationSchedule


class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser('demo-admin', email='demo@example.com')
        cls.farm = Farm.objects.create(
            owner=cls.user,
            name='Somon',
            crop='tomato',
            region='khatlon',
            area_m2=200,
            soil_moisture=55,
            temperature=20,
            rainfall_mm=0,
        )
        cls.yesterday = timezone.localdate() - timedelta(days=1)
        cls.task = IrrigationSchedule.objects.create(
            farm=cls.farm, date=cls.yesterday, time=time(7), water_liters=120
        )

    def test_date_remains_editable_in_russian_and_tajik(self):
        for language in ['ru', 'tg']:
            with self.subTest(language=language), translation.override(language):
                self.assertIn(
                    f'value="{self.yesterday.isoformat()}"',
                    str(ScheduleForm(instance=self.task)['date']),
                )

    def test_partial_status_updates_keep_derived_fields_in_sync(self):
        self.task.status = 'done'
        self.task.save(update_fields=['status'])
        self.task.refresh_from_db()
        self.assertEqual(self.task.completed_on, timezone.localdate())
        self.task.water_liters = 140
        self.task.status = 'planned'
        self.task.save(update_fields=['status', 'water_liters'])
        self.task.refresh_from_db()
        self.assertIsNone(self.task.completed_on)
        self.assertEqual(self.task.planned_liters, 140)

    def test_admin_archive_and_restore_track_the_timestamp(self):
        self.farm.is_deleted = True
        self.farm.save(update_fields=['is_deleted'])
        self.farm.refresh_from_db()
        self.assertIsNotNone(self.farm.deleted_at)
        self.farm.is_deleted = False
        self.farm.save(update_fields=['is_deleted'])
        self.farm.refresh_from_db()
        self.assertIsNone(self.farm.deleted_at)

    def test_email_rule_applies_to_settings(self):
        User.objects.create_user('other', email='other@example.com')
        self.assertFalse(
            SettingsForm({'email': 'OTHER@example.com'}, instance=self.user).is_valid()
        )
        self.assertTrue(SettingsForm({'email': 'DEMO@example.com'}, instance=self.user).is_valid())

    def test_overdue_schedule_can_be_completed_from_history(self):
        self.client.force_login(self.user)
        url = reverse('schedule_done', args=[self.task.pk])
        self.assertContains(self.client.get(reverse('history')), url)
        self.client.post(url)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, 'done')

    def test_admin_expense_and_schedule_fields(self):
        self.client.force_login(self.user)
        self.assertIn(Expense, admin.site._registry)
        self.assertEqual(self.client.get(reverse('admin:farm_expense_changelist')).status_code, 200)
        response = self.client.get(
            reverse('admin:farm_irrigationschedule_change', args=[self.task.pk])
        )
        self.assertContains(response, 'name="method"')
        self.assertContains(response, 'name="duration_minutes"')

    def test_done_schedule_opens_history_after_saving(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse('schedule_create'),
            {
                'farm': self.farm.pk,
                'date': self.yesterday.isoformat(),
                'time': '07:00',
                'water_liters': '1380',
                'method': 'drip',
                'status': 'done',
                'duration_minutes': '69',
            },
        )
        self.assertRedirects(response, reverse('history'))
        self.assertContains(self.client.get(response.url), '1380')

    def test_admin_rejects_invalid_farm_readings(self):
        self.client.force_login(self.user)
        url = reverse('admin:farm_farm_add')
        data = dict(
            owner=self.user.pk,
            name='Test field',
            crop='wheat',
            region='sughd',
            area_m2=100,
            soil_moisture=150,
            temperature=22,
            rainfall_mm=0,
        )
        response = self.client.post(url, data)
        self.assertIn('soil_moisture', response.context['adminform'].form.errors)
        self.assertFalse(Farm.objects.filter(name='Test field').exists())
