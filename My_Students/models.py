from django.db import models
import uuid
from django.utils import timezone
from django.contrib.auth.models import User


# -------------------
# SETTINGS MODEL
# -------------------
class Settings(models.Model):
    """Global institute settings"""
    institute_name = models.CharField(max_length=200, default="My Institute")
    logo = models.ImageField(upload_to="logo/", null=True, blank=True)

    def __str__(self):
        return self.institute_name


# -------------------
# COURSE MODEL
# -------------------
class Course(models.Model):
    """Courses offered by the institute"""
    name = models.CharField(max_length=200, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.name} ({self.price})"


# -------------------
# STUDENT MODEL
# -------------------
class Student(models.Model):
    """Student master model"""
    GENDER_CHOICES = [
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    ]

    # Personal details
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    birthdate = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    city = models.CharField(max_length=100, blank=True)
    area = models.CharField(max_length=100, blank=True)

    # Admission details
    admission_date = models.DateField(default=timezone.now, db_index=True)

    # Course enrollment
    courses = models.ManyToManyField(Course, blank=True, related_name="students")

    # Miscellaneous
    image = models.ImageField(upload_to="students/", null=True, blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return self.name

    # Utility methods
    def total_course_fee(self):
        """Total fee for all enrolled courses"""
        return sum(c.price for c in self.courses.all())

    def total_paid(self):
        """Total amount student has paid"""
        return sum(f.amount for f in self.fee_set.all())

    def balance(self):
        """Remaining balance after payments"""
        return max(0, self.total_course_fee() - self.total_paid())

    def last_payment_date(self):
        """Most recent fee payment date"""
        last_payment = self.fee_set.order_by("-date").first()
        return last_payment.date if last_payment else None


# -------------------
# FEE MODEL
# -------------------
class Fee(models.Model):
    """Fee payments made by students"""
    PAYMENT_CHOICES = [
        ("Cash", "Cash"),
        ("Cheque", "Cheque"),
        ("Online", "Online"),
        ("Net Banking", "Net Banking"),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    receipt_no = models.CharField(max_length=50, blank=True, unique=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    date = models.DateField(default=timezone.now, db_index=True)
    payment_mode = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default="Cash")
    remarks = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.student.name} - {self.receipt_no}"

    def save(self, *args, **kwargs):
        if not self.receipt_no:
            self.receipt_no = f"REC-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


# -------------------
# ATTENDANCE MODEL
# -------------------
from django.db import models
from django.utils import timezone

class Attendance(models.Model):
    STATUS_CHOICES = [
        ("Present", "Present"),
        ("Absent", "Absent"),
        ("Leave", "Leave"),
    ]

    student = models.ForeignKey(
        "Student",  # assuming you already have a Student model
        on_delete=models.CASCADE,
        related_name="attendances"
    )
    date = models.DateField(default=timezone.now, db_index=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="Present")
    remarks = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ("student", "date")   # only one record per student per day
        ordering = ["-date"]

    def __str__(self):
        return f"{self.student.name} - {self.date} - {self.status}"


# views.py
from django.shortcuts import render, redirect
from .models import Student, Attendance
from django.utils import timezone

def mark_attendance(request):
    students = Student.objects.all()

    if request.method == "POST":
        for student in students:
            status = request.POST.get(f"status_{student.id}")
            remarks = request.POST.get(f"remarks_{student.id}")
            if status:  # only save if status was selected
                Attendance.objects.update_or_create(
                    student=student,
                    date=timezone.now().date(),
                    defaults={"status": status, "remarks": remarks},
                )
        return redirect("attendance_report")

    return render(request, "mark_attendance.html", {"students": students})
