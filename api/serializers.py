from rest_framework import serializers
from attendence.models import Semester,Subject,Student,TimeTableSlot,AttendenceEvent,AttendenceSummary,Device,User,Teaching,Section,Activity
from django.contrib.auth.hashers import make_password
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from django.conf import settings

class SafeTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        try:
            refresh = RefreshToken(attrs["refresh"])
        except TokenError as e:
            raise InvalidToken(e.args[0])

        sjwt = getattr(settings, "SIMPLE_JWT", {})
        user_id_claim = sjwt.get("USER_ID_CLAIM", "user_id")
        user_id_field = sjwt.get("USER_ID_FIELD", "id")
        user_id = refresh.payload.get(user_id_claim)

        if not User.objects.filter(**{user_id_field: user_id}).exists():
            raise AuthenticationFailed("User not found.", code="user_not_found")

        return super().validate(attrs)
    
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id','email','password','name','role']
        read_only_fields = ['id']
        extra_kwargs = {
            'password': {'write_only': True},
        }
        
    def create(self, validated_data):
        try:
            validated_data['password'] = make_password(validated_data['password'])
        except:
            pass
        return super().create(validated_data)

class DeviceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = '__all__'
        
    def to_representation(self, instance):
        data = super().to_representation(instance)
        section = SectionSerializer(Section.objects.get(id=instance.section.id)).data
        data['section'] = section
        return data
    
class SemesterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Semester
        fields = '__all__'

class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = '__all__'

class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = '__all__'

class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = ['id','roll_no','name','email','phone','section','semester']
        read_only_fields = ['id']
    
class TimeTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimeTableSlot
        fields = '__all__'
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        section = SectionSerializer(Section.objects.get(id=instance.section.id)).data
        subject = SubjectSerializer(Subject.objects.get(id=instance.subject.id)).data
        data['section'] = section
        data['subject'] = subject
        return data
        
class AttendenceEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttendenceEvent
        fields = ['id','date','slot','student','confidence']
        
class AttendenceSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = AttendenceSummary
        fields = '__all__'
        
    def to_representation(self, instance):
        data = super().to_representation(instance)
        student = StudentSerializer(Student.objects.get(id=instance.student.id)).data
        slot = TimeTableSerializer(TimeTableSlot.objects.get(id=instance.slot.id)).data
        data['slot'] = slot
        data['student'] = student
        return data
    
class TeachingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teaching
        fields = '__all__'
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['subject'] = SubjectSerializer(instance.subject).data
        data['professor'] = UserSerializer(instance.professor).data
        data['section'] = SectionSerializer(instance.section).data
        return data

class ActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Activity
        fields = '__all__'
    
    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['user'] = UserSerializer(instance.user).data
        return data