from django.urls import path
from .views import StaffCreateAPIView, StaffListAPIView, StaffToggleStatusAPIView

urlpatterns = [
    path('', StaffListAPIView.as_view(), name='staff-list'),
    path('create/', StaffCreateAPIView.as_view(), name='staff-create'),
    path('<int:staff_id>/status/', StaffToggleStatusAPIView.as_view(), name='staff-toggle-status'),
]
