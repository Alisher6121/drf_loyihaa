from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from config.demo import demo_user
from gym.models import PLANS, Booking, GroupClass, Membership, Workout

WORKOUTS = [
    ("Ertalabki yoga", "yoga", "beginner", 60, "Cho'zilish va nafas mashqlari, kunni yengil boshlash uchun."),
    ("Kuchli tana", "strength", "middle", 60, "Shtanga va gantellar bilan butun tana mashqlari."),
    ("Kardio portlash", "cardio", "middle", 45, "Yugurish yo'lakchasi va velotrenajyorda intervalli mashq."),
    ("Boks asoslari", "boxing", "beginner", 90, "Zarba texnikasi, himoya va oyoq harakati."),
    ("Zumba", "dance", "beginner", 45, "Lotin musiqasi ostida quvnoq raqs mashqi."),
]

# (kun, soat, daqiqa, mashg'ulot, zal, joylar)
SCHEDULE = [
    (1, 8, 0, "Ertalabki yoga", "b", 12), (1, 18, 0, "Kuchli tana", "a", 15), (1, 19, 30, "Boks asoslari", "ring", 8),
    (2, 8, 0, "Ertalabki yoga", "b", 12), (2, 18, 30, "Zumba", "a", 20),
    (3, 7, 30, "Kardio portlash", "a", 15), (3, 19, 0, "Boks asoslari", "ring", 8),
    (4, 8, 0, "Ertalabki yoga", "b", 12), (4, 18, 0, "Kuchli tana", "a", 15),
    (5, 10, 0, "Zumba", "a", 20), (5, 11, 0, "Kardio portlash", "b", 15),
]


class Command(BaseCommand):
    help = "Namunaviy mashg'ulotlar, jadval, abonement va foydalanuvchilarni yaratadi"

    def handle(self, *args, **options):
        trainer = demo_user("murabbiy", "trainer")
        member = demo_user("azo", "member")
        for name, kind, level, duration, text in WORKOUTS:
            Workout.objects.get_or_create(
                name=name, defaults={"kind": kind, "level": level, "duration": duration, "description": text}
            )
        today = timezone.localdate()
        for days, hour, minute, workout, room, capacity in SCHEDULE:
            starts_at = timezone.make_aware(datetime.combine(today + timedelta(days=days), time(hour, minute)))
            GroupClass.objects.get_or_create(
                room=room, starts_at=starts_at,
                defaults={"workout": Workout.objects.get(name=workout), "trainer": trainer, "capacity": capacity},
            )
        if not member.memberships.filter(ends_on__gte=today).exists():
            days, price = PLANS["month"]
            Membership.objects.create(
                member=member, plan="month", starts_on=today, ends_on=today + timedelta(days=days - 1), price=price
            )
        first = GroupClass.objects.upcoming().first()
        if first:
            Booking.objects.get_or_create(group_class=first, member=member)
        self.stdout.write(self.style.SUCCESS("Namunaviy ma'lumotlar tayyor."))
