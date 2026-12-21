import django_filters as filters
from django.utils import timezone

from .models import GroupClass, Workout


class GroupClassFilter(filters.FilterSet):
    kind = filters.ChoiceFilter(field_name="workout__kind", choices=Workout.Kind.choices, label="Mashg'ulot turi")
    level = filters.ChoiceFilter(field_name="workout__level", choices=Workout.Level.choices, label="Daraja")
    date = filters.DateFilter(field_name="starts_at", lookup_expr="date", label="Sana")
    upcoming = filters.BooleanFilter(method="filter_upcoming", label="Faqat bo'lajak mashg'ulotlar")

    class Meta:
        model = GroupClass
        fields = ["trainer", "room", "workout"]

    def filter_upcoming(self, queryset, name, value):
        now = timezone.now()
        if value:
            return queryset.filter(starts_at__gte=now, is_cancelled=False)
        return queryset.filter(starts_at__lt=now)
