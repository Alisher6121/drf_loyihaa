from datetime import timedelta

from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import mixins, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .filters import GroupClassFilter
from .models import PLANS, Booking, GroupClass, Membership, Workout
from .permissions import IsClassTrainer, IsMember, IsTrainer, IsTrainerOrReadOnly
from .serializers import (
    AttendanceSerializer,
    BookingSerializer,
    GroupClassSerializer,
    MembershipSerializer,
    PlanSerializer,
    WorkoutSerializer,
)

CANCEL_HOURS = 2


class WorkoutViewSet(viewsets.ModelViewSet):
    queryset = Workout.objects.all()
    serializer_class = WorkoutSerializer
    permission_classes = [IsTrainerOrReadOnly]
    filterset_fields = ["kind", "level"]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "duration"]

    def perform_destroy(self, instance):
        if instance.classes.exists():
            raise ValidationError({"detail": "Bu tur jadvalda ishlatilgan, uni o'chirib bo'lmaydi."})
        instance.delete()


class GroupClassViewSet(viewsets.ModelViewSet):
    serializer_class = GroupClassSerializer
    filterset_class = GroupClassFilter
    ordering_fields = ["starts_at", "capacity"]

    def get_queryset(self):
        return GroupClass.objects.select_related("workout", "trainer").with_places().order_by("starts_at", "id")

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        if self.action == "create":
            return [IsTrainer()]
        return [IsTrainer(), IsClassTrainer()]

    def perform_create(self, serializer):
        serializer.save(trainer=self.request.user)

    def perform_destroy(self, instance):
        if instance.bookings.exists():
            raise ValidationError({"detail": "Yozilganlar bor. Mashg'ulotni o'chirish o'rniga bekor qiling."})
        instance.delete()

    @extend_schema(summary="Mashg'ulotni bekor qilish", request=None, responses=GroupClassSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        group_class = self.get_object()
        group_class.is_cancelled = True
        group_class.save(update_fields=["is_cancelled"])
        return Response(self.get_serializer(group_class).data)

    @extend_schema(summary="Mashg'ulotga yozilganlar", responses=BookingSerializer(many=True))
    @action(detail=True, methods=["get"])
    def members(self, request, pk=None):
        bookings = self.get_object().bookings.select_related("member", "group_class__workout")
        return Response(BookingSerializer(bookings, many=True).data)

    @extend_schema(
        summary="Davomatni belgilash",
        request=AttendanceSerializer,
        responses=inline_serializer("AttendanceResult", {"marked": serializers.IntegerField()}),
    )
    @action(detail=True, methods=["post"])
    def attendance(self, request, pk=None):
        group_class = self.get_object()
        if group_class.starts_at > timezone.now():
            raise ValidationError({"detail": "Mashg'ulot hali boshlanmagan."})
        serializer = AttendanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = set(serializer.validated_data["members"])
        bookings = group_class.bookings.filter(member_id__in=ids)
        if bookings.count() != len(ids):
            raise ValidationError({"members": "Ro'yxatda bu mashg'ulotga yozilmagan a'zo bor."})
        return Response({"marked": bookings.update(attended=True)})


class MembershipViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = MembershipSerializer
    filterset_fields = ["plan"]

    def get_permissions(self):
        if self.action == "plans":
            return [AllowAny()]
        if self.action == "create":
            return [IsMember()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Membership.objects.none()
        queryset = Membership.objects.select_related("member")
        return queryset if user.is_staff else queryset.filter(member=user)

    def perform_create(self, serializer):
        serializer.save(member=self.request.user)

    @extend_schema(summary="Abonement turlari va narxlari", responses=PlanSerializer(many=True))
    @action(detail=False, methods=["get"])
    def plans(self, request):
        labels = dict(Membership.Plan.choices)
        data = [{"plan": key, "label": labels[key], "days": days, "price": price} for key, (days, price) in PLANS.items()]
        return Response(PlanSerializer(data, many=True).data)

    @extend_schema(summary="Abonement kartasini yuklab olish", responses={200: OpenApiTypes.BINARY})
    @action(detail=True, methods=["get"])
    def card(self, request, pk=None):
        membership = self.get_object()
        lines = [
            "SPORT ZALI - ABONEMENT KARTASI",
            "=" * 32,
            f"Raqam: {membership.pk:06d}",
            f"A'zo: {membership.member.username}",
            f"Turi: {membership.get_plan_display()}",
            f"Amal qiladi: {membership.starts_on:%d.%m.%Y} - {membership.ends_on:%d.%m.%Y}",
            f"Narxi: {membership.price} so'm",
        ]
        response = HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="abonement_{membership.pk}.txt"'
        return response


class BookingViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = BookingSerializer
    filterset_fields = ["attended", "group_class"]
    ordering_fields = ["created_at"]

    def get_permissions(self):
        if self.action == "create":
            return [IsMember()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Booking.objects.none()
        queryset = Booking.objects.select_related("group_class__workout", "member")
        return queryset if user.is_staff else queryset.filter(member=user)

    def perform_create(self, serializer):
        serializer.save(member=self.request.user)

    def perform_destroy(self, instance):
        if instance.member_id != self.request.user.id:
            raise PermissionDenied("Yozilishni faqat a'zoning o'zi bekor qiladi.")
        if instance.group_class.starts_at - timezone.now() < timedelta(hours=CANCEL_HOURS):
            raise ValidationError({"detail": f"Mashg'ulotga {CANCEL_HOURS} soatdan kam qolganda bekor qilib bo'lmaydi."})
        instance.delete()
