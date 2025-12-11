from django.urls import path
from .views import (
    StaffCreateAPIView, 
    StaffListAPIView, 
    StaffToggleStatusAPIView,
    StaffUpdateAPIView,
    StaffResetPasswordAPIView,
)

urlpatterns = [
    path('', StaffListAPIView.as_view(), name='staff-list'),
    path('create/', StaffCreateAPIView.as_view(), name='staff-create'),
    path('<int:staff_id>/', StaffUpdateAPIView.as_view(), name='staff-update'),
    path('<int:staff_id>/status/', StaffToggleStatusAPIView.as_view(), name='staff-toggle-status'),
    path('<int:staff_id>/reset-password/', StaffResetPasswordAPIView.as_view(), name='staff-reset-password'),
]
