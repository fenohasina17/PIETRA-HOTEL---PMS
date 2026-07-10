from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import Hotel, HotelFeature, User


@admin.register(Hotel)
class HotelAdmin(admin.ModelAdmin):
    list_display = ('nom', 'code', 'ville', 'categorie_etoiles', 'devise_defaut')
    list_filter = ('categorie_etoiles',)
    search_fields = ('nom', 'ville', 'code')


@admin.register(HotelFeature)
class HotelFeatureAdmin(admin.ModelAdmin):
    list_display = ('hotel', 'module', 'actif')
    list_filter = ('hotel', 'module', 'actif')


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ('username', 'get_full_name', 'hotel', 'role', 'is_staff')
    list_filter = ('hotel', 'role', 'is_staff', 'is_active')
    fieldsets = DjangoUserAdmin.fieldsets + (
        ('PIETRA HOTEL', {'fields': ('hotel', 'role')}),
    )
    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ('PIETRA HOTEL', {'fields': ('hotel', 'role')}),
    )
