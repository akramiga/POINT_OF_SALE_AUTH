from django.shortcuts import render
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .serializers import StaffCreateSerializer, StaffListSerializer
from .models import Staff
from .permissions import IsAdminOrManager
from django.db import transaction
# Create your views here.


# Import invite task - if you don't want celery yet, this function will just log
from users.tasks import send_invite_task 

class StaffCreateAPIView(generics.GenericAPIView):
    serializer_class = StaffCreateSerializer
    permission_classes = [IsAuthenticated, IsAdminOrManager]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        staff = serializer.save()
        # queue invite
        try:
            send_invite_task.delay(staff.user.id, getattr(staff, "_initial_password", None))
        except Exception:
            # If Celery isn't set up, fallback to calling synchronously
            try:
                send_invite_task(staff.user.id, getattr(staff, "_initial_password", None))
            except Exception as exc:
                # don't leak passwords, just log; in real prod use logging
                pass
        response_data = StaffListSerializer(staff, context={"request": request}).data
        return Response(response_data, status=status.HTTP_201_CREATED)

class StaffListAPIView(generics.ListAPIView):
    queryset = Staff.objects.select_related("user").all()
    serializer_class = StaffListSerializer
    permission_classes = [IsAuthenticated, IsAdminOrManager]

class StaffToggleStatusAPIView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated, IsAdminOrManager]

    def patch(self, request, staff_id, *args, **kwargs):
        staff = get_object_or_404(Staff, id=staff_id)
        # prevent lower level staff toggling higher level
        user_role = getattr(request.user.staff_profile, "role", None)
        ROLE_LEVELS = {'waiter':1,'kitchen':2,'manager':3,'admin':4}
        if ROLE_LEVELS.get(staff.role, 0) > ROLE_LEVELS.get(user_role, 0):
            return Response({"detail": "Cannot change status of user"}, status=status.HTTP_403_FORBIDDEN)
        staff.is_active = not staff.is_active
        staff.save(update_fields=["is_active"])
        return Response({"id": staff.id, "is_active": staff.is_active})
