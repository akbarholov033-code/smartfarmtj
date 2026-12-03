from decimal import Decimal

from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Expense, Farm

DATE = forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})


class FarmChoice(forms.Form):
    farm = forms.ModelChoiceField(queryset=Farm.objects.none(), label=_('Farm'))


class ExpenseForm(forms.ModelForm):
    amount = forms.DecimalField(
        label=_('Amount (TJS)'), min_value=Decimal('0.01'), max_digits=14, decimal_places=2
    )

    class Meta:
        model = Expense
        fields = ['farm', 'category', 'amount', 'date', 'note']
        widgets = {'date': DATE}


class ReportForm(FarmChoice):
    start = forms.DateField(label=_('From'), widget=DATE)
    end = forms.DateField(label=_('Through'), widget=DATE)

    def clean(self):
        values = super().clean()
        if values.get('start') and values.get('end') and values['end'] < values['start']:
            raise forms.ValidationError(_('End date must follow start date.'))
        return values
