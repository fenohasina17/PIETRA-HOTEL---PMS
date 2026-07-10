from django.contrib import admin

from .models import HousekeepingTask


@admin.register(HousekeepingTask)
class HousekeepingTaskAdmin(admin.ModelAdmin):
    list_display = ('room', 'type', 'date', 'statut', 'assignee', 'duree_estimee_min')
    list_filter = ('type', 'statut', 'room__hotel')
    date_hierarchy = 'date'
