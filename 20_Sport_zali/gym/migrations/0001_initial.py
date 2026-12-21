import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import config.validators


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Workout",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=60, unique=True, verbose_name="Nomi")),
                ("kind", models.CharField(choices=[("yoga", "Yoga"), ("strength", "Kuch mashqlari"), ("cardio", "Kardio"), ("boxing", "Boks"), ("dance", "Raqs")], max_length=10, verbose_name="Turi")),
                ("level", models.CharField(choices=[("beginner", "Boshlang'ich"), ("middle", "O'rta"), ("advanced", "Yuqori")], default="beginner", max_length=10, verbose_name="Daraja")),
                ("description", models.TextField(blank=True, verbose_name="Tavsif")),
                ("duration", models.PositiveSmallIntegerField(default=60, validators=[django.core.validators.MinValueValidator(30), django.core.validators.MaxValueValidator(120)], verbose_name="Davomiyligi (daqiqa)")),
                ("image", models.ImageField(blank=True, upload_to="workouts/", validators=[config.validators.validate_file_size], verbose_name="Rasm")),
            ],
            options={"verbose_name": "Mashg'ulot turi", "verbose_name_plural": "Mashg'ulot turlari", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="GroupClass",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("starts_at", models.DateTimeField(verbose_name="Boshlanish vaqti")),
                ("room", models.CharField(choices=[("a", "Katta zal"), ("b", "Kichik zal"), ("ring", "Ring")], max_length=4, verbose_name="Zal")),
                ("capacity", models.PositiveSmallIntegerField(default=15, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(40)], verbose_name="Joylar soni")),
                ("is_cancelled", models.BooleanField(default=False, verbose_name="Bekor qilingan")),
                ("trainer", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="classes", to=settings.AUTH_USER_MODEL, verbose_name="Murabbiy")),
                ("workout", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="classes", to="gym.workout", verbose_name="Mashg'ulot turi")),
            ],
            options={"verbose_name": "Mashg'ulot", "verbose_name_plural": "Jadval", "ordering": ["starts_at", "id"]},
        ),
        migrations.CreateModel(
            name="Membership",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("plan", models.CharField(choices=[("month", "1 oy"), ("quarter", "3 oy"), ("year", "1 yil")], max_length=8, verbose_name="Turi")),
                ("starts_on", models.DateField(verbose_name="Boshlanadi")),
                ("ends_on", models.DateField(verbose_name="Tugaydi")),
                ("price", models.PositiveIntegerField(verbose_name="Narxi (so'm)")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Sotib olingan")),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="memberships", to=settings.AUTH_USER_MODEL, verbose_name="A'zo")),
            ],
            options={"verbose_name": "Abonement", "verbose_name_plural": "Abonementlar", "ordering": ["-starts_on", "-id"]},
        ),
        migrations.CreateModel(
            name="Booking",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("attended", models.BooleanField(default=False, verbose_name="Keldi")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Yozilgan")),
                ("group_class", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to="gym.groupclass", verbose_name="Mashg'ulot")),
                ("member", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to=settings.AUTH_USER_MODEL, verbose_name="A'zo")),
            ],
            options={
                "verbose_name": "Yozilish",
                "verbose_name_plural": "Yozilishlar",
                "ordering": ["-created_at", "-id"],
                "constraints": [models.UniqueConstraint(fields=("group_class", "member"), name="one_booking_per_class")],
            },
        ),
    ]
