from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Notification, Presence, Seance, UserProfile
from django.contrib.auth import get_user_model

@receiver(post_save, sender=get_user_model())
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=Seance)
def create_presence_records(sender, instance, created, **kwargs):
    if created:
        for eleve in instance.groupe.membres.filter(is_student=True):
            Presence.objects.create(seance=instance, eleve=eleve)