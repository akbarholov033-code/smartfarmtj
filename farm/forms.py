from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _

from .models import Farm, IrrigationSchedule


def unique_email(email, user_id=None):
    """Одинаковая проверка почты при регистрации и редактировании профиля."""
    email = email.strip().lower()
    if email and User.objects.filter(email__iexact=email).exclude(pk=user_id).exists():
        raise forms.ValidationError(_('This email is already registered.'))
    return email


class RegisterForm(UserCreationForm):
    email = forms.EmailField(label=_('Email'), required=True)

    class Meta:
        model = User
        fields = ['username', 'email']

    def clean_email(self):
        return unique_email(self.cleaned_data['email'])


class FarmForm(forms.ModelForm):
    class Meta:
        model = Farm
        labels = {
            'name': _('Name'),
            'area_m2': _('Area (m²)'),
            'crop': _('Crop'),
            'region': _('Region'),
            'soil_moisture': _('Soil moisture (%)'),
            'temperature': _('Temperature (°C)'),
            'rainfall_mm': _('Rainfall (mm)'),
        }
        fields = [
            'name',
            'area_m2',
            'crop',
            'region',
            'soil_moisture',
            'temperature',
            'rainfall_mm',
            'latitude',
            'longitude',
        ]

    def clean(self):
        data = super().clean()
        lat, lon = data.get('latitude'), data.get('longitude')
        if (lat is None) != (lon is None):
            raise forms.ValidationError(_('Enter both coordinates.'))
        if lat is not None and not -90 <= lat <= 90:
            self.add_error('latitude', _('Latitude must be between -90 and 90.'))
        if lon is not None and not -180 <= lon <= 180:
            self.add_error('longitude', _('Longitude must be between -180 and 180.'))
        return data

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if not name:
            raise forms.ValidationError(_('Enter a farm name.'))
        return name

    def clean_area_m2(self):
        value = self.cleaned_data['area_m2']
        if value <= 0:
            raise forms.ValidationError(_('Area must be greater than zero.'))
        return value

    def clean_soil_moisture(self):
        value = self.cleaned_data['soil_moisture']
        if not 0 <= value <= 100:
            raise forms.ValidationError(_('Soil moisture must be from 0 to 100.'))
        return value

    def clean_temperature(self):
        value = self.cleaned_data['temperature']
        if not -50 <= value <= 60:
            raise forms.ValidationError(_('Temperature must be from -50 to 60 °C.'))
        return value

    def clean_rainfall_mm(self):
        value = self.cleaned_data['rainfall_mm']
        if value < 0:
            raise forms.ValidationError(_('Rainfall cannot be negative.'))
        return value


class ScheduleForm(forms.ModelForm):
    class Meta:
        model = IrrigationSchedule
        labels = {
            'farm': _('Farm'),
            'date': _('Date'),
            'time': _('Time'),
            'water_liters': _('Water (L)'),
            'status': _('Status'),
            'note': _('Note'),
        }
        fields = [
            'farm',
            'date',
            'time',
            'water_liters',
            'status',
            'method',
            'duration_minutes',
            'note',
        ]
        widgets = {
            'date': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'time': forms.TimeInput(format='%H:%M:%S', attrs={'type': 'time', 'step': '1'}),
        }

    def clean_water_liters(self):
        value = self.cleaned_data['water_liters']
        if value <= 0:
            raise forms.ValidationError(_('Water must be greater than zero.'))
        return value


class CalculatorForm(forms.Form):
    MONTHS = [
        (1, _('January')),
        (2, _('February')),
        (3, _('March')),
        (4, _('April')),
        (5, _('May')),
        (6, _('June')),
        (7, _('July')),
        (8, _('August')),
        (9, _('September')),
        (10, _('October')),
        (11, _('November')),
        (12, _('December')),
    ]
    farm = forms.ModelChoiceField(label=_('Farm'), queryset=Farm.objects.none())
    month = forms.TypedChoiceField(label=_('Month'), choices=MONTHS, coerce=int)
    method = forms.ChoiceField(
        label=_('Method'),
        choices=[('furrow', _('Furrow')), ('sprinkler', _('Sprinkler')), ('drip', _('Drip'))],
    )
    flow_lpm = forms.FloatField(
        initial=100,
        label=_('Pump flow (L/min)'),
        widget=forms.TextInput(attrs={'inputmode': 'decimal'}),
    )

    def __init__(self, data=None, *args, **kwargs):
        if data is not None:
            data = data.copy()
            if 'flow_lpm' in data:
                data['flow_lpm'] = data['flow_lpm'].strip().replace(',', '.')
        super().__init__(data, *args, **kwargs)

    def clean_flow_lpm(self):
        value = self.cleaned_data['flow_lpm']
        if value <= 0:
            raise forms.ValidationError(_('Flow must be greater than zero.'))
        return value


class SettingsForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name']

    def clean_email(self):
        return unique_email(self.cleaned_data['email'], self.instance.pk)
