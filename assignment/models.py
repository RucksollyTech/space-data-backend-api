from django.db import models
from django.conf import settings

# Create your models here.
from django.contrib.auth.models import User
from django.contrib.auth.models import AbstractUser


class Observation(models.Model):

    target_body_name = models.CharField(max_length=500)
    center_body_name = models.CharField(max_length=500)
    epoch = models.DateTimeField()

    orbital_elements = models.JSONField(null=True, blank=True)
    state_vector = models.JSONField(null=True, blank=True)

    record_payload = models.TextField()
    update_reason = models.TextField(default="N/A")
    edited = models.DateTimeField(null=True, blank=True)

    record_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="observations"
    )
    record_time_received = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.target_body_name} around {self.center_body_name}" 

class CustomUser(AbstractUser):
    email = models.EmailField(unique=True)
    nickname = models.CharField(max_length=255)

class Observatory(models.Model):
    observation = models.ForeignKey(
        Observation,
        related_name="observatory",
        on_delete=models.CASCADE
    )
    latitude = models.FloatField()
    longitude = models.FloatField()
    observatory_name = models.CharField(max_length=255)
    observatory_weather = models.JSONField(null=True, blank=True)

    def __str__(self):
        return self.observatory_name


class Collection(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="collections"
    )
    observations = models.ManyToManyField(
        Observation,
        related_name="collections",
        blank=True
    )

    def __str__(self):
        return f"Collection {self.id}"


























