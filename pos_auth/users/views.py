from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


class CurrentUserView(APIView):
    """Get current authenticated user's profile"""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        staff = getattr(user, 'staff_profile', None)
        
        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": staff.role if staff else None,
            "is_active": staff.is_active if staff else False,
            "created_at": staff.created_at if staff else None
        })


class ChangePasswordView(APIView):
    """Allow authenticated users to change their own password"""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        user = request.user
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        
        # Validate required fields
        if not old_password or not new_password:
            return Response(
                {"error": "Both old_password and new_password are required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check old password
        if not user.check_password(old_password):
            return Response(
                {"error": "Old password is incorrect"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate new password strength
        try:
            validate_password(new_password, user)
        except ValidationError as e:
            return Response(
                {"error": list(e.messages)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if new password is same as old
        if user.check_password(new_password):
            return Response(
                {"error": "New password must be different from old password"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Set new password
        user.set_password(new_password)
        user.save()
        
        return Response({
            "message": "Password changed successfully. Please login again with your new password."
        })