from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_trainer(user):
    return bool(user and user.is_authenticated and (user.is_staff or user.role == "trainer"))


class IsTrainer(BasePermission):
    message = "Bu amal faqat murabbiy uchun."

    def has_permission(self, request, view):
        return is_trainer(request.user)


class IsTrainerOrReadOnly(IsTrainer):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or super().has_permission(request, view)


class IsClassTrainer(BasePermission):
    message = "Bu mashg'ulot sizga tegishli emas."

    def has_object_permission(self, request, view, obj):
        return request.user.is_staff or obj.trainer_id == request.user.id


class IsMember(BasePermission):
    message = "Bu amal zal a'zosi uchun."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role == "member")
