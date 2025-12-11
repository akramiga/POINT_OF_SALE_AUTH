from django.shortcuts import render
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from .serializers import StaffCreateSerializer, StaffListSerializer
from .models import Staff
from .permissions import IsAdminOrManager
from django.db import transaction
import logging
import secrets

logger = logging.getLogger(__name__)
User = get_user_model()

# Import invite task
from users.tasks import send_invite_task 


class StaffCreateAPIView(generics.GenericAPIView):
    """Create new staff member - Admin/Manager only"""
    serializer_class = StaffCreateSerializer
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        staff = serializer.save()
        
        # Queue invite task
        try:
            if hasattr(send_invite_task, 'delay'):
                send_invite_task.delay(staff.user.id, getattr(staff, "_initial_password", None))
                logger.info(f"Invite task queued for user {staff.user.id}")
            else:
                send_invite_task(staff.user.id, getattr(staff, "_initial_password", None))
                logger.info(f"Invite sent synchronously for user {staff.user.id}")
        except Exception as exc:
            logger.error(f"Failed to send invite for user {staff.user.id}: {str(exc)}")
        
        response_data = StaffListSerializer(staff, context={"request": request}).data
        return Response(response_data, status=status.HTTP_201_CREATED)


class StaffListAPIView(generics.ListAPIView):
    """List all staff members - Admin/Manager only"""
    queryset = Staff.objects.select_related("user").filter(deleted_at__isnull=True)
    serializer_class = StaffListSerializer
    permission_classes = [IsAuthenticated, IsAdminOrManager]


class StaffUpdateAPIView(generics.GenericAPIView):
    """Update staff details - Admin/Manager only"""
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def patch(self, request, staff_id):
        staff = get_object_or_404(Staff, id=staff_id, deleted_at__isnull=True)
        
        # Check role hierarchy
        user_role = getattr(request.user.staff_profile, "role", None)
        ROLE_LEVELS = {'waiter': 1, 'kitchen': 2, 'manager': 3, 'admin': 4}
        
        if ROLE_LEVELS.get(staff.role, 0) > ROLE_LEVELS.get(user_role, 0):
            return Response(
                {"detail": "Cannot update higher role user"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Update allowed fields
        user = staff.user
        updated = False
        
        if 'first_name' in request.data:
            user.first_name = request.data['first_name']
            updated = True
            
        if 'last_name' in request.data:
            user.last_name = request.data['last_name']
            updated = True
            
        if 'email' in request.data:
            email = request.data['email']
            if User.objects.filter(email=email).exclude(id=user.id).exists():
                return Response(
                    {"error": "Email already exists"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.email = email
            user.username = email
            updated = True
        
        if updated:
            user.save()
        
        # Update role if provided and authorized
        if 'role' in request.data:
            new_role = request.data['role']
            if new_role not in dict(Staff.ROLE_CHOICES):
                return Response(
                    {"error": "Invalid role"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if ROLE_LEVELS.get(new_role, 0) > ROLE_LEVELS.get(user_role, 0):
                return Response(
                    {"detail": "Cannot assign higher role than yours"},
                    status=status.HTTP_403_FORBIDDEN
                )
            staff.role = new_role
            staff.save()
        
        logger.info(f"Staff {staff.id} updated by {request.user.email}")
        return Response(StaffListSerializer(staff).data)


class StaffToggleStatusAPIView(generics.GenericAPIView):
    """Toggle staff active status - Admin/Manager only"""
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def patch(self, request, staff_id, *args, **kwargs):
        staff = get_object_or_404(Staff, id=staff_id, deleted_at__isnull=True)
        
        # Prevent lower level staff toggling higher level
        user_role = getattr(request.user.staff_profile, "role", None)
        ROLE_LEVELS = {'waiter': 1, 'kitchen': 2, 'manager': 3, 'admin': 4}
        
        if ROLE_LEVELS.get(staff.role, 0) > ROLE_LEVELS.get(user_role, 0):
            return Response(
                {"detail": "Cannot change status of higher role user"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        staff.is_active = not staff.is_active
        staff.save(update_fields=["is_active"])
        
        logger.info(f"Staff {staff.id} status toggled to {staff.is_active} by {request.user.email}")
        
        return Response({"id": staff.id, "is_active": staff.is_active})


class StaffResetPasswordAPIView(generics.GenericAPIView):
    """Reset staff password - Admin/Manager only"""
    permission_classes = [IsAuthenticated, IsAdminOrManager]
    
    def post(self, request, staff_id):
        staff = get_object_or_404(Staff, id=staff_id, deleted_at__isnull=True)
        
        # Check role hierarchy
        user_role = getattr(request.user.staff_profile, "role", None)
        ROLE_LEVELS = {'waiter': 1, 'kitchen': 2, 'manager': 3, 'admin': 4}
        
        if ROLE_LEVELS.get(staff.role, 0) > ROLE_LEVELS.get(user_role, 0):
            return Response(
                {"detail": "Cannot reset password for higher role user"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Generate new password
        new_password = secrets.token_urlsafe(12)
        
        staff.user.set_password(new_password)
        staff.user.save()
        
        # Send notification
        try:
            if hasattr(send_invite_task, 'delay'):
                send_invite_task.delay(staff.user.id, new_password)
            else:
                send_invite_task(staff.user.id, new_password)
        except Exception as exc:
            logger.error(f"Failed to send password reset notification: {exc}")
        
        logger.info(f"Password reset for staff {staff.id} by {request.user.email}")
        
        return Response({
            "message": "Password reset successful. New password sent to user.",
            "email": staff.user.email,
            # NOTE: Remove temporary_password in production - send via email only
            "temporary_password": new_password
        })