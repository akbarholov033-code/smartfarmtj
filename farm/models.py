from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Farm(models.Model):
    CROP_CHOICES = [
        ('cotton', _('Cotton')),
        ('wheat', _('Wheat')),
        ('tomato', _('Tomato')),
        ('potato', _('Potato')),
        ('grapes', _('Grapes')),
        ('onion', _('Onion')),
        ('other', _('Other')),
    ]
    REGION_CHOICES = [
        ('dushanbe', _('Dushanbe')),
        ('sughd', _('Sughd')),
        ('khatlon', _('Khatlon')),
        ('gbao', _('Gorno-Badakhshan')),
        ('rrs', _('Districts of Republican Subordination')),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    area_m2 = models.FloatField()
    crop = models.CharField(max_length=20, choices=CROP_CHOICES)
    region = models.CharField(max_length=20, choices=REGION_CHOICES)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    soil_moisture = models.IntegerField()
    temperature = models.FloatField()
    rainfall_mm = models.FloatField()
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def active_for(cls, user):
        """Фермы пользователя, доступные в рабочем пространстве."""
        return cls.objects.filter(owner=user, is_deleted=False)

    def save(self, *args, **kwargs):
        self.name = self.name.strip()
        fields = kwargs.get('update_fields')
        if fields is None or 'is_deleted' in fields:
            if self.is_deleted:
                self.deleted_at = self.deleted_at or timezone.now()
            else:
                self.deleted_at = None
            if fields is not None:
                kwargs['update_fields'] = set(fields) | {'deleted_at'}
        super().save(*args, **kwargs)

    def soft_delete(self):
        self.is_deleted = True
        self.save(update_fields=['is_deleted'])

    def restore(self):
        self.is_deleted = False
        self.save(update_fields=['is_deleted'])

    def __str__(self):
        return self.name


class IrrigationSchedule(models.Model):
    STATUS_CHOICES = [('planned', _('Planned')), ('done', _('Done'))]

    farm = models.ForeignKey(Farm, on_delete=models.CASCADE)
    date = models.DateField()
    time = models.TimeField()
    water_liters = models.FloatField()
    planned_liters = models.FloatField(null=True, blank=True, editable=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='planned')
    method = models.CharField(
        max_length=12,
        blank=True,
        choices=[('furrow', _('Furrow')), ('sprinkler', _('Sprinkler')), ('drip', _('Drip'))],
    )
    completed_on = models.DateField(null=True, blank=True, editable=False)
    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def on_active_farms(cls, user):
        return cls.objects.select_related('farm').filter(farm__owner=user, farm__is_deleted=False)

    def save(self, *args, **kwargs):
        # Запоминаем план до завершения полива. После завершения water_liters — фактический расход.
        fields = kwargs.get('update_fields')
        if fields is None or 'status' in fields or 'water_liters' in fields:
            status, volume = self.status, self.water_liters
            if fields is not None and not {'status', 'water_liters'}.issubset(fields):
                stored = type(self).objects.values('status', 'water_liters').get(pk=self.pk)
                if 'status' not in fields:
                    status = stored['status']
                if 'water_liters' not in fields:
                    volume = stored['water_liters']
            derived = set()
            if status == 'planned':
                self.planned_liters = volume
                self.completed_on = None
                derived.update(['planned_liters', 'completed_on'])
            elif self.completed_on is None:
                # У старых завершённых записей дата исполнения могла быть пустой.
                already_done = (
                    self.pk and type(self).objects.filter(pk=self.pk, status='done').exists()
                )
                self.completed_on = self.date if already_done else timezone.localdate()
                derived.add('completed_on')
            if fields is not None:
                kwargs['update_fields'] = set(fields) | derived
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.farm.name} — {self.date}'


class FarmRecord(models.Model):
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE)
    date = models.DateField(default=timezone.localdate)

    class Meta:
        abstract = True
        ordering = ['-date', '-pk']


class Expense(FarmRecord):
    CATEGORIES = [
        ('water', _('Water')),
        ('fertilizer', _('Fertilizers')),
        ('seed', _('Seeds')),
        ('equipment', _('Equipment')),
        ('workers', _('Workers')),
        ('transport', _('Transportation')),
        ('other', _('Other expenses')),
    ]
    category = models.CharField(max_length=12, choices=CATEGORIES)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    note = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f'{self.farm} · {self.amount} TJS'


class Fertilizer(FarmRecord):
    crop = models.CharField(max_length=20, choices=Farm.CROP_CHOICES)
    area_m2 = models.FloatField()
    product = models.CharField(
        max_length=20,
        choices=[
            ('urea', _('Urea · 46% N')),
            ('potash', _('Potash · 60% K₂O')),
            ('tsp', _('Triple superphosphate · 46% P₂O₅')),
        ],
    )
    rate = models.FloatField()

    @property
    def quantity(self):
        concentration = 0.60 if self.product == 'potash' else 0.46
        return self.area_m2 / 10000 * self.rate / concentration


class Notice(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    event = models.CharField(max_length=150)
    title = models.CharField(max_length=120)
    detail = models.CharField(max_length=220)
    created = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)
    dismissed = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['owner', 'event'], name='unique_farm_notice')
        ]
        ordering = ['-created']


class MarketQuote(models.Model):
    crop = models.CharField(max_length=20, choices=Farm.CROP_CHOICES)
    market = models.CharField(max_length=120)
    date = models.DateField()
    price = models.DecimalField(max_digits=14, decimal_places=4)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['crop', 'market', 'date'], name='unique_market_quote')
        ]
