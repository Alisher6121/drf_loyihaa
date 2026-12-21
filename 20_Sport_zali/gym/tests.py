from datetime import datetime, time, timedelta
from io import BytesIO

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

from users.models import User

from .models import Booking, GroupClass, Membership, Workout


def at(days, hour, minute=0):
    """Bugundan `days` kun keyin, Toshkent vaqti bilan soat hour:minute."""
    day = timezone.localdate() + timedelta(days=days)
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


class GymTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.today = timezone.localdate()
        self.trainer = User.objects.create_user("aziz", "aziz@test.uz", "x", role="trainer")
        self.trainer2 = User.objects.create_user("bek", "bek@test.uz", "x", role="trainer")
        self.ali = User.objects.create_user("ali", "ali@test.uz", "x", role="member")
        self.vali = User.objects.create_user("vali", "vali@test.uz", "x", role="member")
        self.yoga = Workout.objects.create(name="Ertalabki yoga", kind="yoga", duration=60)
        self.boxing = Workout.objects.create(name="Boks", kind="boxing", level="advanced", duration=90)
        Membership.objects.create(
            member=self.ali, plan="month", starts_on=self.today, ends_on=self.today + timedelta(days=29), price=350000
        )
        self.tomorrow = self.make_class(self.yoga, at(1, 9))

    def make_class(self, workout, starts_at, room="a", capacity=10, trainer=None):
        return GroupClass.objects.create(
            workout=workout, trainer=trainer or self.trainer, starts_at=starts_at, room=room, capacity=capacity
        )

    def book(self, user, group_class):
        self.client.force_authenticate(user)
        return self.client.post("/api/bookings/", {"group_class": group_class.pk})

    def test_trainer_role_is_not_open(self):
        data = {"username": "xaker", "email": "x@test.uz", "password": "Murakkab#2026", "role": "trainer"}
        self.assertEqual(self.client.post("/api/auth/register/", data).status_code, 400)

    def test_trainer_creates_workout_with_image(self):
        buffer = BytesIO()
        Image.new("RGB", (10, 10), "pink").save(buffer, "PNG")
        data = {"name": "Zumba", "kind": "dance", "duration": 45,
                "image": SimpleUploadedFile("zumba.png", buffer.getvalue(), content_type="image/png")}
        self.client.force_authenticate(self.ali)
        self.assertEqual(self.client.post("/api/workouts/", data, format="multipart").status_code, 403)
        self.client.force_authenticate(self.trainer)
        data["image"].seek(0)
        response = self.client.post("/api/workouts/", data, format="multipart")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn("/media/workouts/", response.data["image"])
        short = {"name": "Qisqa", "kind": "cardio", "duration": 20}
        self.assertEqual(self.client.post("/api/workouts/", short).status_code, 400)
        self.assertEqual(self.client.delete(f"/api/workouts/{self.yoga.pk}/").status_code, 400)  # jadvalda bor

    def test_room_overlap_and_future_only(self):
        self.client.force_authenticate(self.ali)
        data = {"workout": self.boxing.pk, "starts_at": at(2, 10).isoformat(), "room": "a", "capacity": 12}
        self.assertEqual(self.client.post("/api/classes/", data).status_code, 403)
        self.client.force_authenticate(self.trainer)
        response = self.client.post("/api/classes/", data)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual((response.data["trainer_name"], response.data["free_places"]), ("aziz", 12))
        self.assertEqual(self.client.post("/api/classes/", {**data, "starts_at": at(2, 11).isoformat()}).status_code, 400)
        self.assertEqual(self.client.post("/api/classes/", {**data, "starts_at": at(2, 9, 30).isoformat()}).status_code, 400)
        self.assertEqual(self.client.post("/api/classes/", {**data, "starts_at": at(2, 11, 30).isoformat()}).status_code, 201)
        self.assertEqual(self.client.post("/api/classes/", {**data, "room": "ring"}).status_code, 201)
        self.assertEqual(self.client.post("/api/classes/", {**data, "starts_at": at(-1, 10).isoformat()}).status_code, 400)

    def test_membership_queue_and_plans(self):
        plans = self.client.get("/api/memberships/plans/").data
        self.assertEqual([plan["plan"] for plan in plans], ["month", "quarter", "year"])
        self.client.force_authenticate(self.vali)
        first = self.client.post("/api/memberships/", {"plan": "month"}).data
        self.assertEqual((first["starts_on"], first["price"], first["is_active"]), (str(self.today), 350000, True))
        second = self.client.post("/api/memberships/", {"plan": "quarter"}).data
        self.assertEqual(second["starts_on"], str(self.today + timedelta(days=30)))
        self.assertEqual(second["ends_on"], str(self.today + timedelta(days=119)))
        self.assertEqual(self.client.post("/api/memberships/", {"plan": "year"}).status_code, 400)
        self.client.force_authenticate(self.trainer)
        self.assertEqual(self.client.post("/api/memberships/", {"plan": "month"}).status_code, 403)

    def test_booking_rules(self):
        self.assertEqual(self.book(self.vali, self.tomorrow).status_code, 400)  # abonement yo'q
        self.assertEqual(self.book(self.trainer, self.tomorrow).status_code, 403)
        response = self.book(self.ali, self.tomorrow)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["workout_name"], "Ertalabki yoga")
        self.assertEqual(self.book(self.ali, self.tomorrow).status_code, 400)  # takror
        full = self.make_class(self.boxing, at(3, 18), room="ring", capacity=1)
        Booking.objects.create(group_class=full, member=self.vali)
        self.assertEqual(self.book(self.ali, full).status_code, 400)
        cancelled = self.make_class(self.yoga, at(4, 9))
        GroupClass.objects.filter(pk=cancelled.pk).update(is_cancelled=True)
        self.assertEqual(self.book(self.ali, cancelled).status_code, 400)
        past = self.make_class(self.yoga, timezone.now() - timedelta(hours=1), room="b")
        self.assertEqual(self.book(self.ali, past).status_code, 400)
        far = self.make_class(self.yoga, at(40, 9))
        self.assertEqual(self.book(self.ali, far).status_code, 400)  # abonement tugagan bo'ladi

    def test_max_two_classes_per_day(self):
        second = self.make_class(self.boxing, at(1, 12), room="ring")
        third = self.make_class(self.yoga, at(1, 18), room="b")
        self.assertEqual(self.book(self.ali, self.tomorrow).status_code, 201)
        self.assertEqual(self.book(self.ali, second).status_code, 201)
        self.assertEqual(self.book(self.ali, third).status_code, 400)

    def test_free_places_and_filters(self):
        self.make_class(self.boxing, at(2, 18), room="ring", trainer=self.trainer2)
        self.make_class(self.yoga, timezone.now() - timedelta(days=1), room="b")
        self.book(self.ali, self.tomorrow)
        self.client.force_authenticate(None)
        url = "/api/classes/"
        first = self.client.get(url, {"upcoming": "true"}).data
        self.assertEqual(first["count"], 2)
        self.assertEqual(first["results"][0]["free_places"], 9)
        self.assertEqual(self.client.get(url, {"kind": "boxing"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"trainer": self.trainer2.pk}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"date": str(self.today + timedelta(days=1))}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"upcoming": "false"}).data["count"], 1)

    def test_cancel_booking_window(self):
        soon = self.make_class(self.yoga, timezone.now() + timedelta(hours=1), room="b")
        later = self.make_class(self.boxing, timezone.now() + timedelta(hours=3), room="ring")
        soon_id = self.book(self.ali, soon).data["id"]
        later_id = self.book(self.ali, later).data["id"]
        self.client.force_authenticate(self.vali)
        self.assertEqual(self.client.delete(f"/api/bookings/{later_id}/").status_code, 404)
        self.client.force_authenticate(self.ali)
        self.assertEqual(self.client.delete(f"/api/bookings/{soon_id}/").status_code, 400)
        self.assertEqual(self.client.delete(f"/api/bookings/{later_id}/").status_code, 204)

    def test_attendance(self):
        started = self.make_class(self.yoga, timezone.now() - timedelta(minutes=10), room="b")
        Booking.objects.create(group_class=started, member=self.ali)
        url = f"/api/classes/{started.pk}/attendance/"
        self.client.force_authenticate(self.trainer2)
        self.assertEqual(self.client.post(url, {"members": [self.ali.pk]}, format="json").status_code, 403)
        self.client.force_authenticate(self.trainer)
        self.assertEqual(self.client.post(url, {"members": [self.vali.pk]}, format="json").status_code, 400)
        response = self.client.post(url, {"members": [self.ali.pk]}, format="json")
        self.assertEqual(response.data, {"marked": 1})
        self.assertTrue(Booking.objects.get(group_class=started).attended)
        future = f"/api/classes/{self.tomorrow.pk}/attendance/"
        self.assertEqual(self.client.post(future, {"members": [self.ali.pk]}, format="json").status_code, 400)
        members = self.client.get(f"/api/classes/{started.pk}/members/").data
        self.assertEqual([item["member_name"] for item in members], ["ali"])

    def test_trainer_manages_only_own_class(self):
        url = f"/api/classes/{self.tomorrow.pk}/"
        self.client.force_authenticate(self.trainer2)
        self.assertEqual(self.client.patch(url, {"capacity": 20}).status_code, 403)
        self.assertEqual(self.client.post(f"{url}cancel/").status_code, 403)
        self.client.force_authenticate(self.trainer)
        self.assertEqual(self.client.patch(url, {"capacity": 20}).data["capacity"], 20)
        self.book(self.ali, self.tomorrow)
        self.client.force_authenticate(self.trainer)
        self.assertEqual(self.client.patch(url, {"capacity": 0}).status_code, 400)
        self.assertEqual(self.client.delete(url).status_code, 400)
        self.assertTrue(self.client.post(f"{url}cancel/").data["is_cancelled"])

    def test_membership_card_download(self):
        membership = self.ali.memberships.get()
        url = f"/api/memberships/{membership.pk}/card/"
        self.client.force_authenticate(self.vali)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_authenticate(self.ali)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn("Turi: 1 oy", response.content.decode())
