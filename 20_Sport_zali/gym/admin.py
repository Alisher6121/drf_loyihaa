from django.contrib import admin

from .models import Booking, GroupClass, Membership, Workout


@admin.register(Workout)
class WorkoutAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "level", "duration")
    list_filter = ("kind", "level")


@admin.register(GroupClass)
class GroupClassAdmin(admin.ModelAdmin):
    list_display = ("workout", "trainer", "starts_at", "room", "capacity", "is_cancelled")
    list_filter = ("room", "is_cancelled", "workout__kind")


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("member", "plan", "starts_on", "ends_on", "price")
    list_filter = ("plan",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("member", "group_class", "attended", "created_at")
    list_filter = ("attended",)
