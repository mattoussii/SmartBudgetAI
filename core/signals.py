
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import Account


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_account(sender, instance, created, **kwargs):
    if created:
        Account.objects.get_or_create(
            user=instance,
            defaults={
                "name": "My Account",
                "opening_balance": 0,
                "opening_date": timezone.localdate(),
                "currency": "TND",
            },
        )
