from datetime import timedelta

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Count
from django.utils import timezone

from config.validators import validate_file_size

MAX_DURATION = 120  # daqiqa

# Abonement turi: (kunlar soni, narxi so'mda)
PLANS = {
    "month": (30, 350000),
    "quarter": (90, 900000),
    "year": (365, 3000000),
}


class Workout(models.Model):
    class Kind(models.TextChoices):
        YOGA = "yoga", "Yoga"
        STRENGTH = "strength", "Kuch mashqlari"
        CARDIO = "cardio", "Kardio"
        BOXING = "boxing", "Boks"
        DANCE = "dance", "Raqs"

    class Level(models.TextChoices):
        BEGINNER = "beginner", "Boshlang'ich"
        MIDDLE = "middle", "O'rta"
        ADVANCED = "advanced", "Yuqori"

    name = models.CharField("Nomi", max_length=60, unique=True)
    kind = models.CharField("Turi", max_length=10, choices=Kind.choices)
    level = models.CharField("Daraja", max_length=10, choices=Level.choices, default=Level.BEGINNER)
    description = models.TextField("Tavsif", blank=True)
    duration = models.PositiveSmallIntegerField(
        "Davomiyligi (daqiqa)", default=60, validators=[MinValueValidator(30), MaxValueValidator(MAX_DURATION)]
    )
    image = models.ImageField("Rasm", upload_to="workouts/", blank=True, validators=[validate_file_size])

    class Meta:
        verbose_name = "Mashg'ulot turi"
        verbose_name_plural = "Mashg'ulot turlari"
        ordering = ["name"]

    def __str__(self):
        return self.name


class GroupClassQuerySet(models.QuerySet):
    def with_places(self):
        return self.annotate(booked=Count("bookings"))

    def upcoming(self):
        return (
            self.filter(starts_at__gte=timezone.now(), is_cancelled=False)
            .select_related("workout", "trainer")
            .with_places()
            .order_by("starts_at", "id")
        )


class GroupClass(models.Model):
    class Room(models.TextChoices):
        BIG = "a", "Katta zal"
        SMALL = "b", "Kichik zal"
        RING = "ring", "Ring"

    workout = models.ForeignKey(Workout, on_delete=models.PROTECT, related_name="classes", verbose_name="Mashg'ulot turi")
    trainer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="classes", verbose_name="Murabbiy"
    )
    starts_at = models.DateTimeField("Boshlanish vaqti")
    room = models.CharField("Zal", max_length=4, choices=Room.choices)
    capacity = models.PositiveSmallIntegerField(
        "Joylar soni", default=15, validators=[MinValueValidator(1), MaxValueValidator(40)]
    )
    is_cancelled = models.BooleanField("Bekor qilingan", default=False)

    objects = GroupClassQuerySet.as_manager()

    class Meta:
        verbose_name = "Mashg'ulot"
        verbose_name_plural = "Jadval"
        ordering = ["starts_at", "id"]

    def __str__(self):
        return f"{self.workout} | {timezone.localtime(self.starts_at):%d.%m %H:%M}"

    @property
    def ends_at(self):
        return self.starts_at + timedelta(minutes=self.workout.duration)

    @property
    def free_places(self):
        booked = getattr(self, "booked", None)  # with_places() annotatsiyasi bo'lsa qo'shimcha so'rov yo'q
        if booked is None:
            booked = self.bookings.count()
        return max(self.capacity - booked, 0)


class Membership(models.Model):
    class Plan(models.TextChoices):
        MONTH = "month", "1 oy"
        QUARTER = "quarter", "3 oy"
        YEAR = "year", "1 yil"

    member = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships", verbose_name="A'zo"
    )
    plan = models.CharField("Turi", max_length=8, choices=Plan.choices)
    starts_on = models.DateField("Boshlanadi")
    ends_on = models.DateField("Tugaydi")
    price = models.PositiveIntegerField("Narxi (so'm)")
    created_at = models.DateTimeField("Sotib olingan", auto_now_add=True)

    class Meta:
        verbose_name = "Abonement"
        verbose_name_plural = "Abonementlar"
        ordering = ["-starts_on", "-id"]

    def __str__(self):
        return f"{self.member} | {self.get_plan_display()}"

    @property
    def is_active(self):
        return self.starts_on <= timezone.localdate() <= self.ends_on


class Booking(models.Model):
    group_class = models.ForeignKey(
        GroupClass, on_delete=models.CASCADE, related_name="bookings", verbose_name="Mashg'ulot"
    )
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings", verbose_name="A'zo"
    )
    attended = models.BooleanField("Keldi", default=False)
    created_at = models.DateTimeField("Yozilgan", auto_now_add=True)

    class Meta:
        verbose_name = "Yozilish"
        verbose_name_plural = "Yozilishlar"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["group_class", "member"], name="one_booking_per_class"),
        ]

    def __str__(self):
        return f"{self.member} - {self.group_class}"
