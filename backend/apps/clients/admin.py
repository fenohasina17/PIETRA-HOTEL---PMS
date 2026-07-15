from django.contrib import admin

from .models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('nom', 'hotel', 'telephone', 'email', 'vip')
    list_filter = ('hotel', 'vip')
    search_fields = ('nom', 'telephone', 'email')
