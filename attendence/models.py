from django.db import models
from django.contrib.auth.models import AbstractBaseUser
from django.contrib.auth.base_user import BaseUserManager
from django.utils import timezone
from django.contrib.auth.hashers import make_password
# Create your models here.
class Semester(models.Model):
    name = models.CharField(max_length=128)
    
    def __str__(self):
        return self.name

class Section(models.Model):
    name = models.CharField(max_length=255)
    
    def __str__(self, *args, **kwds):
        return self.name

class Device(models.Model):
    code = models.CharField(max_length=255)
    semester = models.ForeignKey(Semester, on_delete=models.SET_NULL, null=True)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True)
    
    def __str__(self):
        return f'{self.code} - {self.semester.name} - {self.section.name}'

class Subject(models.Model):
    code = models.CharField(max_length=128, unique=True)
    name = models.CharField(max_length=255)
    
    def __str__(self):
        return f'{self.code} - {self.name}'

class Student(models.Model):
    roll_no = models.CharField(max_length=255, unique=True)
    name = models.CharField(max_length=255)
    email = models.EmailField(null=True,blank=True)
    phone = models.CharField(max_length=255, blank=True, null=True)
    section = models.ForeignKey(Section, on_delete=models.PROTECT)
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT)
    
    def __str__(self):
        return f'{self.roll_no} - {self.name}'

class TimeTableSlot(models.Model):
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE)
    section = models.ForeignKey(Section, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    
    weekday = models.IntegerField()
    start = models.TimeField()
    end = models.TimeField()
    
    def __str__(self):
        return f'{self.semester.name} {self.subject.name} {self.start} - {self.end}'
    
class AttendenceEvent(models.Model):
    date = models.DateTimeField(auto_now=True)
    slot = models.ForeignKey(TimeTableSlot, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    confidence = models.FloatField()

class AttendenceSummary(models.Model):
    date = models.DateField(default=timezone.now)
    slot = models.ForeignKey(TimeTableSlot, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    status = models.CharField(max_length=255, choices=[("Present","Present"),("Absent","Absent")])
    first_seen_at = models.DateTimeField(null=True, blank=True)
    max_confidence = models.FloatField(null=True, blank=True)
    
class UserManager(BaseUserManager):
    use_in_migrations = True
    def create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError(_("The Email must be set"))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

class Roles(models.TextChoices):
    PROFESSOR = "Professor"
    PROCTOR = "Proctor"
    ADMIN = "Admin"
    HOD = "HOD"

class User(AbstractBaseUser):
    email = models.EmailField(unique=True, blank=False, null=False)
    name = models.CharField(max_length=255)
    password = models.CharField(max_length=255)
    role = models.CharField(max_length=255, choices=Roles.choices)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_created=True, auto_now_add=True)
    USERNAME_FIELD = 'email'
    objects = UserManager()
    
    def __str__(self):
        return f'{self.name} - {self.email} - {self.role}'
    
    def set_password(self, raw_password):
        self.password = make_password(raw_password)
    
class Teaching(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE)
    section = models.ForeignKey(Section, on_delete=models.CASCADE)
    professor = models.ForeignKey(User, on_delete=models.CASCADE)
    
    def __str__(self):
        return f'{self.professor.name} - {self.subject.name} - {self.semester.name} {self.section.name}'
    
class Activity(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    time = models.DateTimeField(auto_now=True)