from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("workouts", views.WorkoutViewSet)
router.register("classes", views.GroupClassViewSet, basename="groupclass")
router.register("memberships", views.MembershipViewSet, basename="membership")
router.register("bookings", views.BookingViewSet, basename="booking")

urlpatterns = router.urls
