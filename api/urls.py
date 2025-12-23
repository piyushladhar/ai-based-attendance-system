from rest_framework.routers import DefaultRouter
from django.urls import path,include
from .views import AttendenceEventView,StudentView,SemesterView,SubjectView,TimeTableSlotView,DeviceView,AttendenceSummaryView,UserView,ActivityView,SafeTokenRefreshView
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenVerifyView
)
router = DefaultRouter()
router.register('event',AttendenceEventView, basename='event')
router.register('attendance',AttendenceSummaryView,basename='attendance')
router.register('student',StudentView,basename='student')
router.register('semester',SemesterView,basename='semester')
router.register('subject',SubjectView,basename='subject')
router.register('timetable',TimeTableSlotView,basename='timetable')
router.register('device',DeviceView,basename='device')
router.register('professor',UserView,basename='professor')
router.register('activity', ActivityView, basename='activity')
urlpatterns = [
    path('',include(router.urls)),
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', SafeTokenRefreshView.as_view(), name='token_refresh'),
    path('token/verify/', TokenVerifyView.as_view(), name='token_verify'),
]
