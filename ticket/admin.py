from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User  # Add this import
from .models import Profile, Bus, Route, Schedule, Booking, Announcement

class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'

class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    list_select_related = ('profile',)

    def get_inline_instances(self, request, obj=None):
        if not obj:
            return list()
        return super().get_inline_instances(request, obj)

# First unregister the default User admin
admin.site.unregister(User)

# Then register User with our custom admin
admin.site.register(User, CustomUserAdmin)

@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ('bus_number', 'bus_name', 'bus_type', 'capacity', 'is_active', 'features')
    list_filter = ('bus_type', 'is_active')
    search_fields = ('bus_number', 'bus_name')

@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('source', 'destination', 'distance', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('source', 'destination')

@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ('bus', 'route', 'departure_time', 'arrival_time', 'price_per_km', 'is_active')
    list_filter = ('is_active', 'bus__bus_type')
    search_fields = ('bus__bus_number', 'route__source', 'route__destination')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'schedule', 'journey_date', 'status')
    list_filter = ('status',)
    search_fields = ('user__username', 'schedule__bus__bus_number')

@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('title', 'content')
    