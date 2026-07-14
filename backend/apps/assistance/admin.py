from django.contrib import admin

from .models import AssistanceRequest


@admin.register(AssistanceRequest)
class AssistanceRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'hotel', 'sejour', 'statut', 'cree_at')
    list_filter = ('hotel', 'statut')
