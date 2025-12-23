# tasks.py
from datetime import datetime, timedelta
from django.db import transaction
from django.utils import timezone
from celery import shared_task
from .models import TimeTableSlot, Student, AttendenceEvent, AttendenceSummary
from django.db.models import Min, Max
from django.db.models import F
from django.db.models import Min, Max, F, Case, When, Value

START_GRACE_MIN = 5
FINALIZE_GRACE_MIN = 5

def _dt(date, t, tz):  
    return timezone.make_aware(datetime.combine(date, t), tz)

@shared_task
def finalize_recent_slots_idempotent():
    now = timezone.localtime()
    today = now.date()
    start_grace = timedelta(minutes=START_GRACE_MIN)
    end_grace   = timedelta(minutes=FINALIZE_GRACE_MIN)

    slots = TimeTableSlot.objects.filter(weekday=now.weekday())

    for slot in slots:
        start_dt = _dt(today, slot.start, now.tzinfo)
        end_dt   = _dt(today, slot.end,   now.tzinfo)

        if start_dt <= now < start_dt + start_grace:
            with transaction.atomic():
                
                TimeTableSlot.objects.select_for_update().filter(pk=slot.pk).exists()

                cohort_ids = list(
                    Student.objects.filter(
                        semester=slot.semester, section=slot.section
                    ).values_list("id", flat=True)
                )
                existing_ids = set(
                    AttendenceSummary.objects
                    .select_for_update()  
                    .filter(date=today, slot=slot)
                    .values_list("student_id", flat=True)
                )
                missing = [sid for sid in cohort_ids if sid not in existing_ids]

                if missing:
                    AttendenceSummary.objects.bulk_create(
                        [
                            AttendenceSummary(
                                date=today, slot=slot, student_id=sid, status="Absent"
                            )
                            for sid in missing
                        ],

                        ignore_conflicts=True,
                    )

        
        if start_dt <= now < end_dt:
            with transaction.atomic():
                TimeTableSlot.objects.select_for_update().filter(pk=slot.pk).exists()

                cohort_ids = list(
                    Student.objects.filter(
                        semester=slot.semester, section=slot.section
                    ).values_list("id", flat=True)
                )
                existing_ids = set(
                    AttendenceSummary.objects
                    .select_for_update()
                    .filter(date=today, slot=slot)
                    .values_list("student_id", flat=True)
                )
                missing = [sid for sid in cohort_ids if sid not in existing_ids]

                if missing:
                    AttendenceSummary.objects.bulk_create(
                        [
                            AttendenceSummary(
                                date=today, slot=slot, student_id=sid, status="Absent"
                            )
                            for sid in missing
                        ],
                        ignore_conflicts=True,
                    )

        
        if start_dt <= now < end_dt + end_grace:
            with transaction.atomic():
                presents = (
                    AttendenceEvent.objects.filter(
                        slot=slot,
                        date__gte=start_dt,
                        date__lte=now,   
                    )
                    .values("student_id")
                    .annotate(
                        first_seen_at=Min("date"),
                        max_confidence=Max("confidence"),
                    )
                )
                for row in presents:
                    sid        = row["student_id"]
                    first_seen = row["first_seen_at"]
                    max_conf   = row["max_confidence"]
                    status_val = "Present" if first_seen <= end_dt else "Late"

                    obj, created = AttendenceSummary.objects.get_or_create(
                        date=today, slot=slot, student_id=sid,
                        defaults={
                            "status":         status_val,
                            "first_seen_at":  first_seen,
                            "max_confidence": max_conf,
                        },
                    )
                    if not created:
                        AttendenceSummary.objects.filter(pk=obj.pk).update(
                            status = status_val,
                            first_seen_at = Case(
                                When(first_seen_at__isnull=True, then=Value(first_seen)),
                                When(first_seen_at__gt=first_seen, then=Value(first_seen)),
                                default=F("first_seen_at"),
                            ),
                            max_confidence = Case(
                                When(max_confidence__lt=max_conf, then=Value(max_conf)),
                                When(max_confidence__isnull=True, then=Value(max_conf)),
                                default=F("max_confidence"),
                            ),
                        )