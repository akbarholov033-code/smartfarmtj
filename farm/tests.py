from datetime import date, time, timedelta

from django.contrib.auth.models import Group, Permission, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .irrigation import calculate
from .models import Farm, IrrigationSchedule


class FarmTests(TestCase):
    def setUp(self):
        group, created = Group.objects.get_or_create(name='Farmers')
        for name in ['view_farm', 'add_farm', 'change_farm', 'delete_farm',
                     'view_irrigationschedule', 'add_irrigationschedule',
                     'change_irrigationschedule', 'delete_irrigationschedule']:
            group.permissions.add(Permission.objects.get(codename=name, content_type__app_label='farm'))
        self.user_a = User.objects.create_user(username='alice', password='testpass123')
        self.user_b = User.objects.create_user(username='bob', password='testpass123')
        self.user_a.groups.add(group)
        self.user_b.groups.add(group)
        self.farm = Farm.objects.create(owner=self.user_a, name='  Field A  ', area_m2=1000,
                                        crop='cotton', region='sughd', soil_moisture=55,
                                        temperature=20, rainfall_mm=1)
        self.schedule = IrrigationSchedule.objects.create(
            farm=self.farm, date=timezone.localdate() + timedelta(days=1),
            time=time(6), water_liters=100, status='planned')

    def test_calculator_known_values(self):
        # May: ETo=.32*(.46*20+8)=5.504; ETc=6.3296;
        # net=(6.3296-.8)*.5=2.7648 mm, or 2764.8 L on 1000 m2.
        result = calculate(1000, 'cotton', 55, 20, 1, 5, 'furrow', 100)
        self.assertAlmostEqual(result['eto'], 5.504)
        self.assertAlmostEqual(result['etc'], 6.3296)
        self.assertAlmostEqual(result['effective_rain'], .8)
        self.assertAlmostEqual(result['soil_factor'], .5)
        self.assertAlmostEqual(result['net_mm'], 2.7648)
        self.assertAlmostEqual(result['net_liters'], 2764.8)
        self.assertAlmostEqual(result['gross_liters'], 4608)
        self.assertAlmostEqual(result['duration_minutes'], 46.08)
        self.assertAlmostEqual(result['drip_liters'], 3072)
        self.assertAlmostEqual(result['saving_liters'], 1536)
        self.assertEqual(result['interval_days'], 3)
        self.assertAlmostEqual(result['schedule_liters'], 13824)

    def test_other_user_farm_and_schedule_return_404(self):
        self.client.force_login(self.user_b)
        self.assertEqual(self.client.get(reverse('farm_detail', args=[self.farm.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('farm_update', args=[self.farm.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('schedule_update', args=[self.schedule.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('schedule_delete', args=[self.schedule.pk])).status_code, 404)

    def test_register_adds_group_and_can_open_farms(self):
        response = self.client.post(reverse('register'), {
            'username': 'newfarmer', 'email': 'farmer@example.com',
            'password1': 'StrongPass123!', 'password2': 'StrongPass123!',
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='newfarmer')
        self.assertTrue(user.groups.filter(name='Farmers').exists())
        self.assertEqual(user.groups.get(name='Farmers').permissions.count(), 8)
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('farm_list')).status_code, 200)

    def test_soft_delete_restore_and_destroy(self):
        self.client.force_login(self.user_a)
        self.assertEqual(self.client.post(reverse('farm_delete', args=[self.farm.pk])).status_code, 302)
        self.farm.refresh_from_db()
        self.assertTrue(self.farm.is_deleted)
        self.assertIsNotNone(self.farm.deleted_at)
        self.assertNotContains(self.client.get(reverse('farm_list')), 'Field A')
        self.assertEqual(self.client.post(reverse('farm_restore', args=[self.farm.pk])).status_code, 302)
        self.farm.refresh_from_db()
        self.assertFalse(self.farm.is_deleted)
        self.assertContains(self.client.get(reverse('farm_list')), 'Field A')
        self.client.post(reverse('farm_delete', args=[self.farm.pk]))
        self.assertEqual(self.client.post(reverse('farm_destroy', args=[self.farm.pk])).status_code, 302)
        self.assertFalse(Farm.objects.filter(pk=self.farm.pk).exists())

    def test_statistics_use_done_schedules_only(self):
        self.schedule.status = 'done'
        self.schedule.save()
        IrrigationSchedule.objects.create(
            farm=self.farm, date=timezone.localdate(), time=time(7),
            water_liters=200, status='done')
        IrrigationSchedule.objects.create(
            farm=self.farm, date=timezone.localdate(), time=time(8),
            water_liters=999, status='planned')
        self.client.force_login(self.user_a)
        response = self.client.get(reverse('statistics'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['farm_count'], 1)
        self.assertEqual(response.context['total_water'], 300)
        self.assertEqual(response.context['avg_water'], 150)
        self.assertEqual(response.context['by_farm'][0]['liters'], 300)
        self.assertEqual(response.context['by_farm'][0]['percent'], 100)
        self.assertEqual(sum(item['liters'] for item in response.context['by_month']), 300)
        self.assertAlmostEqual(response.context['drip_saving'], 100)

    def test_register_rejects_duplicate_email(self):
        self.user_a.email = 'alice@example.com'
        self.user_a.save()
        response = self.client.post(reverse('register'), {
            'username': 'alice2', 'email': 'ALICE@example.com',
            'password1': 'StrongPass123!', 'password2': 'StrongPass123!',
        })
        self.assertContains(response, 'This email is already registered.')
        self.assertFalse(User.objects.filter(username='alice2').exists())

    def test_calculator_plans_schedule_with_interval_amount(self):
        self.client.force_login(self.user_a)
        response = self.client.post(reverse('calculator'), {
            'farm': self.farm.pk, 'month': 5, 'method': 'furrow', 'flow_lpm': 100})
        self.assertRedirects(response, reverse('schedule_list'))
        # May, same farm as test_calculator_known_values: every 3 days, 3 x 4608 L.
        planned = IrrigationSchedule.objects.filter(farm=self.farm, water_liters=13824)
        self.assertEqual(planned.count(), 1)

    def test_guest_preview_and_action_boundaries(self):
        for page in ['dashboard', 'farm_list', 'calculator', 'schedule_list', 'history', 'statistics']:
            response = self.client.get(reverse(page))
            self.assertContains(response, 'Demo workspace')
            self.assertNotContains(response, self.farm.name)
        for page in ['farm_create', 'schedule_create', 'settings', 'calculator']:
            response = self.client.post(reverse(page))
            self.assertEqual(response.url, reverse('login') + '?next=' + reverse(page))
        self.assertEqual(Farm.objects.count(), 1)
        self.assertEqual(IrrigationSchedule.objects.count(), 1)

    def test_languages_persist_on_guest_and_account_pages(self):
        for language, title in [('ru', 'Мои фермы'), ('tg', 'Хоҷагиҳои ман'), ('en', 'My Farms')]:
            response = self.client.post(reverse('set_language'), {'language': language, 'next': '/farms/'}, follow=True)
            self.assertContains(response, title)
            for page in ['dashboard', 'login', 'register']:
                self.assertContains(self.client.get(reverse(page)), f'lang="{language}"')

    def test_guest_returns_to_create_after_login(self):
        target = reverse('farm_create')
        response = self.client.get(target, follow=True)
        self.assertContains(response, reverse('register') + '?next=' + target)
        response = self.client.post(response.request['PATH_INFO'] + '?next=' + target,
                                    {'username': 'alice', 'password': 'testpass123'})
        self.assertRedirects(response, target)

    def test_drip_reporting_and_calendar(self):
        self.client.force_login(self.user_a)
        self.schedule.method = 'drip'
        self.schedule.duration_minutes = 12
        self.schedule.save()
        calendar = reverse('calendar') + '?month=' + self.schedule.date.strftime('%Y-%m')
        self.assertContains(self.client.get(calendar), self.farm.name)
        self.client.post(reverse('schedule_done', args=[self.schedule.pk]))
        stats = self.client.get(reverse('dashboard')).context
        self.assertEqual(stats['today_water'], 100)
        self.assertAlmostEqual(stats['saved'], 50)
        self.assertEqual(stats['efficiency'], 90)
        self.assertEqual(stats['duration'], 12)
        report = reverse('statistics') + '?format=csv&month=' + timezone.localdate().strftime('%Y-%m')
        self.assertContains(self.client.get(report), 'Field A,100.0,drip,12')
        self.client.logout()
        self.assertNotContains(self.client.get(calendar), self.farm.name)
        self.assertContains(self.client.get(reverse('calendar') + '?month=bad'), 'Regional forecast')

    def test_landing_estimate_is_read_only(self):
        response = self.client.get(reverse('landing'), {'moisture': 38, 'temperature': 30})
        self.assertEqual(response.context['estimate'], calculate(1000, 'grapes', 38, 30, 0, 7, 'drip'))
        self.assertEqual(response.context['farms'], {'active': 1, 'total': 1})
        self.assertEqual(response.context['liters'], 0)
        self.assertNotContains(response, self.farm.name)
        self.assertEqual(self.client.post(reverse('landing')).status_code, 405)
        self.assertEqual(IrrigationSchedule.objects.count(), 1)
        self.assertEqual(Farm.objects.count(), 1)

    def test_workspace_sample_uses_guest_data_for_members(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse('workspace_sample', args=['farm_list']))
        self.assertContains(response, 'Orchard in Sughd')
        self.assertNotContains(response, self.farm.name)
        self.assertEqual(response.headers['X-Frame-Options'], 'SAMEORIGIN')
        self.assertContains(self.client.get(reverse('landing')),
                            'data-leaf-action href="' + reverse('dashboard') + '"')
