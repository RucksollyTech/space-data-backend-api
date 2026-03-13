from django.contrib import admin

# Register your models here.
from .models import CustomUser, Observation, Observatory, Collection


admin.site.register(CustomUser)
admin.site.register(Observation)
admin.site.register(Observatory)
admin.site.register(Collection)