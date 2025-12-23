from rest_framework import mixins,generics,viewsets,views
from .serializers import SemesterSerializer,SubjectSerializer,StudentSerializer,TimeTableSerializer,AttendenceEventSerializer,DeviceSerializer,AttendenceSummarySerializer,UserSerializer,TeachingSerializer,ActivitySerializer
from attendence.models import AttendenceEvent,AttendenceSummary,Device,User,Teaching,Activity
from rest_framework.response import Response
from models.Face import IFace
from datetime import datetime
from attendence.models import Semester,Section,Subject,TimeTableSlot,Student
import os
from rest_framework_simplejwt.authentication import JWTAuthentication
from .permissions import IsProctor,IsProfessor,IsDevice,IsHOD,IsTeaching
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework_simplejwt.views import TokenRefreshView
from .serializers import SafeTokenRefreshSerializer

model_path = "/root/project-main/models/"

class SafeTokenRefreshView(TokenRefreshView):
    serializer_class = SafeTokenRefreshSerializer

class SemesterView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = SemesterSerializer
    queryset = Semester.objects.all()
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated&IsProctor]
    
    def get_queryset(self):
        return super().get_queryset().order_by("name")

    def create(self, request, *args, **kwargs):
        sem = super().create(request, *args, **kwargs)
        try:
            Activity.objects.create(user=self.request.user, title=f"New Semester {sem.data['name']} Added",description=f"User {self.request.user.email} has added a new semester {sem.data['name']}")
        except:
            pass
        return sem
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            Activity.objects.create(user=self.request.user, title=f"Semester {instance.name} Deleted",description=f"User {self.request.user.email} has deleted the semester {instance.name}")
        except:
            pass
        return super().destroy(request, *args, **kwargs)

class SubjectView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = SubjectSerializer
    queryset = Subject.objects.all()
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated&IsHOD]
    
    def create(self, request, *args, **kwargs):
        subj = super().create(request, *args, **kwargs)
        try:
            Activity.objects.create(user=self.request.user, title=f"New Subject {subj.data['name']} Added",description=f"User {self.request.user.email} has added a new subject {subj.data['name']}")
        except:
            pass
        
        return subj
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            Activity.objects.create(user=self.request.user, title=f"Subject {instance.name} Deleted",description=f"User {self.request.user.email} has deleted the subject {instance.name}")
        except:
            pass
        return super().destroy(request, *args, **kwargs)

class DeviceView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = DeviceSerializer
    queryset = Device.objects.all()
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated&IsProctor]
    
    def create(self, request, *args, **kwargs):
        device = super().create(request, *args, **kwargs)
        try:
            Activity.objects.create(user=self.request.user, title=f"New Device {device.data['code']} Added",description=f"User {self.request.user.email} has added a new device {device.data['code']}")
        except:
            pass
        return device
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            Activity.objects.create(user=self.request.user, title=f"Device {instance.code} Deleted",description=f"User {self.request.user.email} has deleted the device {instance.code}")
        except:
            pass
        return super().destroy(request, *args, **kwargs)

    
class TimeTableSlotView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = TimeTableSerializer
    queryset = TimeTableSlot.objects.all()
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated&IsHOD]
    
    def create(self, request, *args, **kwargs):
        timetable = super().create(request, *args, **kwargs)
        try:
            Activity.objects.create(user=self.request.user, title=f"New TimeTable Slot {timetable.data['id']} Added",description=f"User {self.request.user.email} has added a new timetable slot for {timetable.data['semester']['name']} {self.data['section']['name']} {timetable.data['subject']['name']}")
        except:
            pass
        return timetable
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            Activity.objects.create(user=self.request.user, title=f"TimeTable Slot {instance.id} Added",description=f"User {self.request.user.email} has deleted the timetable slot for {instance.semester.name} {instance.section.name} {instance.subject.name}")
        except:
            pass
        return super().destroy(request, *args, **kwargs)
class StudentView(mixins.ListModelMixin,mixins.RetrieveModelMixin,mixins.UpdateModelMixin,mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = StudentSerializer
    queryset = Student.objects.all()
    permission_classes = [IsAuthenticated&IsProctor]
    authentication_classes = [JWTAuthentication]
    
    def get_queryset(self):
        return super().get_queryset().order_by("roll_no")
    
    def get_permissions(self):
        if self.action == 'POST' or self.action == 'DELETE' or self.action == 'UPDATE':
            return [IsAuthenticated&IsProctor]
        else:
            return [IsAuthenticated(),IsProfessor()]
    def create(self, request, *args, **kwargs):
        images = request.FILES.getlist("images")
        if len(images) < 5:
            return Response({"images":"You must upload at least 5 images."}, status=500)
        
        allowed_types = ["image/jpeg", "image/png"]
        allowed_exts = [".jpg", ".jpeg", ".png"]

        for img in images:
            ext = os.path.splitext(img.name)[1].lower()
            if img.content_type not in allowed_types or ext not in allowed_exts:
                return Response(
                    {"images": f"Invalid file {img.name}. Only JPG/PNG allowed."},
                    status=400,
                )
        if request.data.get("section"):
            try:
                request.data['section'] = Section.objects.get(name=request.data['section']).id
            except:
                pass
        else:
            return Response({"message": "You must send section for the student."},status=503)
        student = super().create(request, *args, **kwargs)
        if student:
            images = request.FILES.getlist("images")
            try:
                os.mkdir(model_path+request.data['roll_no'])
            except:
                pass
            for img in images:
                with open(model_path+request.data['roll_no']+"/"+img.name,"wb+") as dest:
                    for chunk in img.chunks():
                        dest.write(chunk)
            iface = IFace()
            iface.load(model_path+"students_ckpt.npz")
            iface.enroll_student(request.data['roll_no'],model_path+request.data['roll_no'])
            iface.save(model_path+"students_ckpt.npz")
            for img in images:
                try:
                    print(model_path+request.data['roll_no']+"/"+img.name)
                    os.remove(model_path+request.data['roll_no']+"/"+img.name)
                except:
                    pass
            try:
                os.remove(model_path+request.data['roll_no']+"/")
            except:
                pass
        
        try:
            Activity.objects.create(user=self.request.user, title=f"New Student {request.data['roll_no']} Added",description=f"User {self.request.user.email} has added a new student {request.data['roll_no']}")
        except:
            pass
        return student
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            Activity.objects.create(user=self.request.user, title=f"Student {instance.roll_no} Deleted",description=f"User {self.request.user.email} has deleted the student {instance.roll_no}")
        except:
            pass
        return super().destroy(request, *args, **kwargs)

class AttendenceSummaryView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = AttendenceSummarySerializer
    queryset = AttendenceSummary.objects.all()
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated&IsTeaching]
    
    def get_queryset(self):
        return super().get_queryset().select_related("student").order_by("student__roll_no", "date") 
    
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @action(methods=["post"], detail=False)
    def get_list(self, request, pk=None):
        date_str   = request.data.get("date")
        semester_i = request.data.get("semester")   
        section_s  = request.data.get("section")    
        subject_c  = request.data.get("subject")   

        is_admin = getattr(request.user, "role", None) == "Admin"


        if not is_admin:
            missing = {}
            if not date_str:
                missing["date"] = "Date is required."
            if not semester_i:
                missing["semester"] = "Semester is required."
            if not section_s:
                missing["section"] = "Section is required."
            if not subject_c:
                missing["subject"] = "Subject is required."
            if missing:
                return Response(missing, status=404)


        dt = None
        if date_str:
            try:
                dt = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                return Response({"date": "Invalid date format. Use YYYY-MM-DD."},
                                status=404)

        semester = None
        if semester_i:
            try:
                semester = Semester.objects.get(id=semester_i)
            except Semester.DoesNotExist:
                return Response({"semester": "Semester not found."},
                                status=404)

        section = None
        if section_s:
            try:
                section = Section.objects.get(name=section_s)
            except Section.DoesNotExist:
                return Response({"section": "Section not found."},
                                status=404)

        subject = None
        if subject_c:
            try:
                subject = Subject.objects.get(code=subject_c)
            except Subject.DoesNotExist:
                return Response({"subject": "Subject not found."},
                                status=404)

        slot_qs = TimeTableSlot.objects.all()
        if semester:
            slot_qs = slot_qs.filter(semester=semester)
        if section:
            slot_qs = slot_qs.filter(section=section)
        if subject:
            slot_qs = slot_qs.filter(subject=subject)
        if dt:
            slot_qs = slot_qs.filter(weekday=dt.weekday())

        if is_admin and not any([dt, semester, section, subject]):
            summaries = AttendenceSummary.objects.all()
            data = AttendenceSummarySerializer(summaries, many=True).data
            return Response(data, status=200)


        if not slot_qs.exists():
            return Response({"message": "No classes found for the given filters."},
                            status=200)

        summary_qs = AttendenceSummary.objects.filter(slot__in=slot_qs)
        if dt:
            summary_qs = summary_qs.filter(date=dt)

        data = AttendenceSummarySerializer(summary_qs, many=True).data
        return Response(data, status=200)
class AttendenceEventView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    serializer_class = AttendenceEventSerializer
    queryset = AttendenceEvent.objects.all()
    permission_classes = [IsDevice]
    authentication_classes = []
    
    def create(self, request, *args, **kwargs):
        device_code = request.data["device"]
        device = None
        if not device_code:
            return Response({"message":"You have to send device code."},status=200)
        try:
            device = Device.objects.get(code=device_code)
        except:
            pass
        if not device:
            return Response({"message":"Device not found."},status=200)
        semester = device.semester
        section = device.section
        now = datetime.now()
        weekday = now.weekday()
        slot = None
        try:
            slot = TimeTableSlot.objects.get(start__lte=now,end__gte=now,semester=semester,section=section,weekday=weekday)
        except:
            pass
        if not slot:
            return Response({"message":"No class at this moment."},status=200)
        
        image_file = request.FILES.get("image")
        if not image_file:
            return Response({"message":"No image file sent."},status=200)
        with open(model_path+image_file.name,"wb+") as f:
            for chunk in image_file.chunks():
                f.write(chunk)

        iface = IFace()
        iface.load(model_path+"students_ckpt.npz")
        recognized_students = iface.recognizeStudent(model_path+image_file.name)
        for recognized_student in recognized_students:
            student = None
            for key in recognized_student.keys():
                try:
                    student = Student.objects.get(roll_no=key,semester=semester,section=section)
                    print(student.name)
                    # AttendenceSummary.objects.get_or_create(slot=slot,student=student,status="Present")
                    if student:
                        AttendenceEvent.objects.create(slot=slot,student=student,confidence=recognized_student[key])
                except:
                    pass
        return Response({"message":"OK"},status=200)
        # return super().create(request, *args, **kwargs)

class UserView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = UserSerializer
    queryset = User.objects.all()
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated&IsHOD]
    
    def create(self, request, *args, **kwargs):
        if not request.data["email"]:
            return Response({"message":"An email address is required."}, status=200)
        return super().create(request, *args, **kwargs)
    
    def get_permissions(self):
        if self.name == "Subjects":
            return [IsAuthenticated()]
        return super().get_permissions()
    
    @action(methods=["GET"],detail=False)
    def subjects(self, request, pk=None):
        teachings = Teaching.objects.filter(professor=request.user)
        return Response(TeachingSerializer(teachings,many=True).data,status=200)
    
class TeachingView(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    serializer_class = TeachingSerializer
    queryset = Teaching.objects.all()
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated&IsHOD]
    
    def create(self, request, *args, **kwargs):
        teaching = super().create(request, *args, **kwargs)
        try:
            Activity.objects.create(user=self.request.user, title=f"New Teaching Record Added",description=f"User {self.request.user.email} has added a new teaching record for {teaching.data['semester']['name']} {teaching.data['section']['name']} {teaching.data['subject']['name']} {teaching.data['professor']['name']}")
        except:
            pass
        
        return teaching
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        try:
            Activity.objects.create(user=self.request.user, title=f"Teaching Record Deleted",description=f"User {self.request.user.email} has deleted the teaching record for {instance.semester.name} {instance.section.name} {instance.subject.name} {instance.professor.name}")
        except:
            pass
        return super().destroy(request, *args, **kwargs)
    
class ActivityView(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = ActivitySerializer
    queryset = Activity.objects.all()
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated&IsHOD]
    
    def list(self, request, *args, **kwargs):
        activities = Activity.objects.all().order_by('-time')
        data = ActivitySerializer(activities[:50],many=True).data
        return Response(data, status=200)