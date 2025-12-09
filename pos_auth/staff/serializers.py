from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Staff
from django.contrib.auth.hashers import make_password
from django.db import transaction

User = get_user_model()

ROLE_LEVELS = {
    'waiter': 1,
    'kitchen': 2,
    'manager': 3,
    'admin': 4,
}

class StaffCreateSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    generate_password = serializers.BooleanField(write_only=True, default=False)
    role = serializers.ChoiceField(choices=Staff.ROLE_CHOICES)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email already exists")
        return value

    def validate_role(self, value):
        # enforce valid role and hierarchy
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError("Unauthorized creation attempt")

        creator_role = getattr(getattr(request.user, "staff_profile", None), "role", None)
        if creator_role is None:
            raise serializers.ValidationError("Creator must have a staff profile with a role")

        if ROLE_LEVELS[value] > ROLE_LEVELS.get(creator_role, 0):
            raise serializers.ValidationError("Cannot create a user with higher role than yours")
        return value

    def create(self, validated_data):
        first_name = validated_data.get("first_name", "")
        last_name = validated_data.get("last_name", "")
        email = validated_data["email"]
        password = validated_data.get("password")
        generate_password = validated_data.get("generate_password", False)
        role = validated_data["role"]

        if not password and generate_password:
            import secrets
            password = secrets.token_urlsafe(10)
        if not password:
            raise serializers.ValidationError({"password": "Provide a password or set generate_password to true"})

        with transaction.atomic():
            user = User.objects.create(
                username=email,
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=make_password(password),
                is_active=True
            )
            staff = Staff.objects.create(user=user, role=role, invited=False, is_active=True)

            # Return staff instance (invite task will be queued by view)
            # We keep password handling is not stored in staff app
            staff._initial_password = password  # attach for invite sending (ephemeral)
            return staff

class StaffListSerializer(serializers.ModelSerializer):
    email = serializers.SerializerMethodField()
    first_name = serializers.SerializerMethodField()
    last_name = serializers.SerializerMethodField()

    class Meta:
        model = Staff
        fields = ["id", "email", "first_name", "last_name", "role", "is_active", "invited", "created_at"]

    def get_email(self, obj):
        return obj.user.email

    def get_first_name(self, obj):
        return obj.user.first_name

    def get_last_name(self, obj):
        return obj.user.last_name
