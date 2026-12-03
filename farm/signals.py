from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import IrrigationSchedule
from .field_services import notify


@receiver(post_save,sender=IrrigationSchedule)
def completion_notice(sender,instance,raw,**kwargs):
    if not raw and instance.status == 'done':
        notify(instance.farm.owner,f'done:{instance.pk}','Irrigation completed',instance.farm.name)
