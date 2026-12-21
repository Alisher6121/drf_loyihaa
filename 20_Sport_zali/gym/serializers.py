from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import MAX_DURATION, PLANS, Booking, GroupClass, Membership, Workout

MAX_PER_DAY = 2


class WorkoutSerializer(serializers.ModelSerializer):
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)
    level_display = serializers.CharField(source="get_level_display", read_only=True)

    class Meta:
        model = Workout
        fields = ["id", "name", "kind", "kind_display", "level", "level_display", "description", "duration", "image"]


class GroupClassSerializer(serializers.ModelSerializer):
    workout_name = serializers.CharField(source="workout.name", read_only=True)
    kind = serializers.CharField(source="workout.kind", read_only=True)
    trainer_name = serializers.CharField(source="trainer.username", read_only=True)
    room_display = serializers.CharField(source="get_room_display", read_only=True)
    ends_at = serializers.DateTimeField(read_only=True)
    free_places = serializers.IntegerField(read_only=True)

    class Meta:
        model = GroupClass
        fields = [
            "id", "workout", "workout_name", "kind", "trainer_name", "starts_at", "ends_at", "room",
            "room_display", "capacity", "free_places", "is_cancelled",
        ]
        read_only_fields = ["is_cancelled"]

    def validate_starts_at(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("Mashg'ulot faqat kelajak vaqtga qo'yiladi.")
        return value

    def validate(self, attrs):
        instance = self.instance
        workout = attrs.get("workout") or instance.workout
        starts = attrs.get("starts_at") or instance.starts_at
        room = attrs.get("room") or instance.room
        ends = starts + timedelta(minutes=workout.duration)
        # Shu zalda oldinroq boshlanib, hali tugamagan yoki shu vaqt ichida boshlanadigan mashg'ulotlar
        others = GroupClass.objects.filter(
            room=room,
            is_cancelled=False,
            starts_at__lt=ends,
            starts_at__gt=starts - timedelta(minutes=MAX_DURATION),
        ).select_related("workout")
        if instance is not None:
            others = others.exclude(pk=instance.pk)
        if any(other.ends_at > starts for other in others):
            raise serializers.ValidationError({"starts_at": "Bu vaqtda zal band."})
        capacity = attrs.get("capacity")
        if instance is not None and capacity is not None and capacity < instance.bookings.count():
            raise serializers.ValidationError({"capacity": "Joylar soni yozilganlar sonidan kam bo'lmasin."})
        return attrs


class MembershipSerializer(serializers.ModelSerializer):
    plan_display = serializers.CharField(source="get_plan_display", read_only=True)
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = Membership
        fields = ["id", "plan", "plan_display", "starts_on", "ends_on", "price", "is_active", "created_at"]
        read_only_fields = ["starts_on", "ends_on", "price"]

    def validate(self, attrs):
        user = self.context["request"].user
        if user.memberships.filter(starts_on__gt=timezone.localdate()).exists():
            raise serializers.ValidationError("Oldindan faqat bitta abonement sotib olish mumkin.")
        return attrs

    def create(self, validated_data):
        today = timezone.localdate()
        last = (
            Membership.objects.filter(member=validated_data["member"], ends_on__gte=today)
            .order_by("-ends_on")
            .first()
        )
        start = last.ends_on + timedelta(days=1) if last else today
        days, price = PLANS[validated_data["plan"]]
        validated_data.update(starts_on=start, ends_on=start + timedelta(days=days - 1), price=price)
        return super().create(validated_data)


class PlanSerializer(serializers.Serializer):
    plan = serializers.CharField()
    label = serializers.CharField()
    days = serializers.IntegerField()
    price = serializers.IntegerField()


class BookingSerializer(serializers.ModelSerializer):
    workout_name = serializers.CharField(source="group_class.workout.name", read_only=True)
    starts_at = serializers.DateTimeField(source="group_class.starts_at", read_only=True)
    member_name = serializers.CharField(source="member.username", read_only=True)

    class Meta:
        model = Booking
        fields = ["id", "group_class", "workout_name", "starts_at", "member_name", "attended", "created_at"]
        read_only_fields = ["attended"]

    def validate_group_class(self, group_class):
        user = self.context["request"].user
        if group_class.is_cancelled:
            raise serializers.ValidationError("Mashg'ulot bekor qilingan.")
        if group_class.starts_at <= timezone.now():
            raise serializers.ValidationError("Mashg'ulot boshlanib bo'lgan.")
        day = timezone.localtime(group_class.starts_at).date()
        if not user.memberships.filter(starts_on__lte=day, ends_on__gte=day).exists():
            raise serializers.ValidationError("Shu kunga amal qiladigan abonementingiz yo'q.")
        if group_class.bookings.filter(member=user).exists():
            raise serializers.ValidationError("Siz bu mashg'ulotga yozilgansiz.")
        if group_class.bookings.count() >= group_class.capacity:
            raise serializers.ValidationError("Bo'sh joy qolmagan.")
        same_day = user.bookings.filter(group_class__starts_at__date=day, group_class__is_cancelled=False)
        if same_day.count() >= MAX_PER_DAY:
            raise serializers.ValidationError(f"Bir kunda ko'pi bilan {MAX_PER_DAY} ta mashg'ulotga yozilish mumkin.")
        return group_class


class AttendanceSerializer(serializers.Serializer):
    members = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, help_text="Kelgan a'zolar id raqamlari")
