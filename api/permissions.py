from rest_framework.permissions import BasePermission
from attendence.models import Device,Teaching,Subject,Semester,Section
import json

class IsTeaching(BasePermission):
    def has_permission(self, request, view):
        if request.user.role == "Admin":
            return True
        subject = None
        semester = None
        section = None
        teaching = None
        try:
            subject = Subject.objects.get(code=request.data['subject'])
            section = Section.objects.get(name=request.data['section'])
            semester = Semester.objects.get(id=request.data['semester'])
            teaching = Teaching.objects.get(subject=subject,section=section,semester=semester,professor=request.user)
        except:
            pass
        if not teaching:
            return False
        else:
            return True

    
class IsDevice(BasePermission):
    def has_permission(self, request, view):
        device = None
        try:
            device = Device.objects.get(code=request.data["device"])
        except:
            pass
        if device:
            return True
        return False

class IsProctor(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and (request.user.role == "Proctor" or request.user.role == "Admin")

    def has_object_permission(self, request, view, obj):
        return request.user.role == "Admin" or obj.owner == request.user
    
class IsHOD(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and (request.user.role == "HOD" or request.user.role == "Admin")

    def has_object_permission(self, request, view, obj):
        return request.user.role == "Admin" or obj.owner == request.user
    
class IsProfessor(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and (request.user.role == "Professor" or request.user.role == "Admin")

    def has_object_permission(self, request, view, obj):
        return request.user.role == "Admin" or obj.owner == request.user