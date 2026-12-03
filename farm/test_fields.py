import io
import json
from datetime import timedelta
from unittest.mock import patch
from PIL import Image
from django.contrib.auth.models import Permission, User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .field_services import FeedError
from .models import Expense, Farm, Notice

class FieldToolsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user('farmer')
        cls.other = User.objects.create_user('neighbor')
        for user in (cls.owner, cls.other):
            user.user_permissions.add(Permission.objects.get(codename='view_farm'))
        cls.farm = Farm.objects.create(owner=cls.owner, name='Field A', crop='potato', region='sughd', area_m2=10000,
                                      soil_moisture=40, temperature=24, rainfall_mm=0)

    def setUp(self):
        self.client.force_login(self.owner)
        self.day = timezone.localdate()
        cache.clear()

    def test_expense_edit_delete_and_private_records(self):
        data = dict(farm=self.farm.pk, category='water', amount='35.50', date=self.day)
        self.assertEqual(self.client.post(reverse('expenses'),data).status_code,302)
        item = Expense.objects.get()
        url = reverse('edit_expense',args=[item.pk])
        self.assertEqual(self.client.post(url,dict(data,amount='25')).status_code,302)
        self.assertContains(self.client.get(reverse('expenses')),'25.00')
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code,404)
        self.assertEqual(self.client.post(reverse('delete_expense',args=[item.pk])).status_code,404)
        self.client.force_login(self.owner)
        self.client.post(reverse('delete_expense',args=[item.pk]))
        self.assertFalse(Expense.objects.exists())

    def test_report(self):
        pdf=self.client.get(reverse('reports'),dict(farm=self.farm.pk,start=self.day,end=self.day+timedelta(days=500)))
        self.assertEqual(pdf['Content-Type'],'application/pdf')
        self.assertTrue(pdf.content.startswith(b'%PDF-'))
        self.assertContains(self.client.get(reverse('dashboard_metrics')),'crop-ring')

    @patch('farm.field_services.fetch')
    def test_forecast_recalculation_and_alert(self,fetch):
        keys={'time':[(self.day+timedelta(days=i)).isoformat() for i in range(7)],
              'temperature_2m_max':[36]*7,'temperature_2m_min':[15]*7,
              'precipitation_sum':[20]*7,'precipitation_probability_max':[80]*7}
        fetch.return_value=json.dumps(dict(current=dict(temperature_2m=25,relative_humidity_2m=60,
                                     wind_speed_10m=12,time=str(self.day)),daily=keys)).encode()
        response=self.client.get(reverse('field_weather'))
        self.assertEqual(response.context['forecast']['liters'],0)
        self.client.get(reverse('field_weather'))
        self.assertEqual(Notice.objects.count(),4)
        cache.clear()
        fetch.side_effect=FeedError()
        self.assertContains(self.client.get(reverse('field_weather')),'Forecast unavailable')

    def test_removed_routes(self):
        for path in ['/fields/doctor/', '/fields/harvest/', '/fields/map/', '/fields/market/', '/fields/nutrition/']:
            self.assertEqual(self.client.get(path).status_code,404)
