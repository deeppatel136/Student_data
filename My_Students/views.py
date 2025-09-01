from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.urls import reverse
from django.utils import timezone
from django.db.models import Sum, Q, Count
from django.utils.dateparse import parse_date
from django.contrib.auth.decorators import login_required
from datetime import date
from .models import Settings, Course, Student, Fee

# Helper: months between two dates
def months_between(start_date, end_date):
    return (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)

# -------------------
# AUTHENTICATION
# -------------------
def signup_view(request):
    if request.method == 'POST':
        username = request.POST.get('username').strip()
        password = request.POST.get('password').strip()
        email = request.POST.get('email', '').strip()
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
        else:
            user = User.objects.create_user(username=username, password=password, email=email)
            user.is_staff = True
            user.save()
            messages.success(request, "Account created successfully. Please login.")
            return redirect('my_students:login')
    return render(request, 'my_students/signup.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username').strip()
        password = request.POST.get('password').strip()
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('my_students:dashboard')
        else:
            messages.error(request, "Invalid credentials")
    return render(request, 'my_students/login.html')

def logout_view(request):
    logout(request)
    return redirect('my_students:login')

# -------------------
# SETTINGS
# -------------------
def get_settings():
    obj, _ = Settings.objects.get_or_create(id=1)
    return obj

@login_required(login_url='my_students:login')
def settings_view(request):
    settings_obj = get_settings()
    if request.method == 'POST':
        settings_obj.institute_name = request.POST.get('institute_name', settings_obj.institute_name)
        if 'logo' in request.FILES:
            settings_obj.logo = request.FILES['logo']
        settings_obj.save()
        messages.success(request, "Settings saved")
        return redirect('my_students:settings')
    return render(request, 'my_students/settings.html', {'settings': settings_obj})

# -------------------
# DASHBOARD
# -------------------
from django.shortcuts import render
from django.db.models import Sum, Count
from django.contrib.auth.decorators import login_required
from django.utils.dateparse import parse_date
import json

from .models import Student, Fee, Course

@login_required(login_url='my_students:login')
def dashboard(request):
    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')

    students = Student.objects.all()
    fees = Fee.objects.all()

    # Filter by date if provided
    if from_date and to_date:
        from_date = parse_date(from_date)
        to_date = parse_date(to_date)
        students = students.filter(admission_date__range=[from_date, to_date])
        fees = fees.filter(date__range=[from_date, to_date])

    total_students = students.count()
    total_fees = fees.aggregate(total=Sum('amount'))['total'] or 0

    # Calculate total remaining fees dynamically
    total_remaining_fees = sum(student.balance() for student in students)

    # Course enrollment counts
    course_counts_qs = (
        Course.objects.annotate(count=Count('students'))
        .values_list('name', 'count')
        .order_by('-count')
    )

    # Convert to list of tuples for JSON
    course_enrollments = list(course_counts_qs)
    course_enrollments_json = json.dumps(course_enrollments)  # ✅ Safe for JS

    # Top course
    top_course = course_enrollments[0][0] if course_enrollments and course_enrollments[0][1] > 0 else "N/A"

    context = {
        'total_students': total_students,
        'total_fees': total_fees,
        'total_remaining_fees': total_remaining_fees,
        'top_course': top_course,
        'course_enrollments': course_enrollments,
        'course_enrollments_json': course_enrollments_json,  # ✅ Pass JSON to template
    }

    return render(request, 'my_students/dashboard.html', context)


# -------------------
# COURSES CRUD
# -------------------
@login_required(login_url='my_students:login')
def course_list(request):
    courses = Course.objects.all()
    return render(request, 'my_students/course_list.html', {'courses': courses, 'settings': get_settings()})

@login_required(login_url='my_students:login')
def course_add(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        price = request.POST.get('price') or 0
        Course.objects.create(name=name, price=price)
        return redirect('my_students:course_list')
    return render(request, 'my_students/course_add.html', {'settings': get_settings()})

@login_required(login_url='my_students:login')
def course_edit(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if request.method == 'POST':
        course.name = request.POST.get('name')
        course.price = request.POST.get('price') or 0
        course.save()
        return redirect('my_students:course_list')
    return render(request, 'my_students/course_edit.html', {'course': course, 'settings': get_settings()})

@login_required(login_url='my_students:login')
def course_delete(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if request.method == 'POST':
        course.delete()
        return redirect('my_students:course_list')
    return render(request, 'my_students/course_delete.html', {'course': course, 'settings': get_settings()})

# -------------------
# STUDENTS CRUD + SEARCH
# -------------------
@login_required(login_url='my_students:login')
def student_list(request):
    query = request.GET.get('q', '').strip()
    students = Student.objects.all().order_by('-admission_date')

    if query:
        students = students.filter(
            Q(name__icontains=query) |
            Q(phone__icontains=query) |
            Q(email__icontains=query) |
            Q(city__icontains=query) |
            Q(area__icontains=query)
        )

    today = date.today()
    rows = []
    for s in students:
        paid = s.total_paid()
        total = s.total_course_fee()
        if paid >= total and total > 0:
            color = 'green'
        else:
            last_fee = s.fee_set.order_by('-date').first()
            ref_date = last_fee.date if last_fee else s.admission_date
            months = months_between(ref_date, today)
            if months > 2:
                color = 'darkred'
            elif months > 0:
                color = 'orange'
            else:
                color = ''
        rows.append((s, color))

    return render(request, 'my_students/student_list.html', {
        'rows': rows,
        'settings': get_settings(),
        'query': query
    })

@login_required(login_url='my_students:login')
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    total_course_fee = student.total_course_fee()
    total_paid = student.total_paid()
    balance = student.balance()

    fees = Fee.objects.filter(student=student).order_by('-date', '-id')
    last_payment_date = fees.first().date if fees.exists() else None
    courses = student.courses.all()

    context = {
        'student': student,
        'courses': courses,
        'fees': fees,
        'total_course_fee': total_course_fee,
        'total_paid': total_paid,
        'balance': balance,
        'last_payment_date': last_payment_date,
        'settings': get_settings(),
    }
    return render(request, 'my_students/student_detail.html', context)

@login_required(login_url='my_students:login')
def student_add(request):
    courses = Course.objects.all()
    if request.method == 'POST':
        student = Student.objects.create(
            name=request.POST.get('name'),
            phone=request.POST.get('phone'),
            email=request.POST.get('email'),
            admission_date=request.POST.get('admission_date'),
            birthdate=request.POST.get('birthdate'),
            gender=request.POST.get('gender'),
            city=request.POST.get('city'),
            area=request.POST.get('area'),
            notes=request.POST.get('notes', '')
        )

        if 'image' in request.FILES:
            student.image = request.FILES['image']
            student.save()

        course_ids = request.POST.getlist('courses')
        if course_ids:
            student.courses.set(course_ids)
        return redirect('my_students:student_list')

    return render(request, 'my_students/student_add.html', {'courses': courses, 'settings': get_settings()})

@login_required(login_url='my_students:login')
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    courses = Course.objects.all()
    if request.method == 'POST':
        student.name = request.POST.get('name')
        student.phone = request.POST.get('phone')
        student.email = request.POST.get('email')
        student.admission_date = request.POST.get('admission_date')
        student.birthdate = request.POST.get('birthdate')
        student.gender = request.POST.get('gender')
        student.city = request.POST.get('city')
        student.area = request.POST.get('area')
        student.notes = request.POST.get('notes', '')

        if 'image' in request.FILES:
            student.image = request.FILES['image']
        student.save()

        course_ids = request.POST.getlist('courses')
        student.courses.set(course_ids)
        return redirect('my_students:student_list')

    return render(request, 'my_students/student_edit.html', {
        'student': student,
        'courses': courses,
        'settings': get_settings()
    })

@login_required(login_url='my_students:login')
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        student.delete()
        return redirect('my_students:student_list')
    return render(request, 'my_students/student_delete.html', {'student': student, 'settings': get_settings()})

# -------------------
# FEES
# -------------------
@login_required(login_url='my_students:login')
def fee_add(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    if request.method == 'POST':
        amount = request.POST.get('amount') or 0
        payment_mode = request.POST.get('payment_mode', 'Cash')
        remarks = request.POST.get('remarks', '')
        Fee.objects.create(
            student=student,
            amount=amount,
            payment_mode=payment_mode,
            remarks=remarks
        )
        messages.success(request, f"Fee of ₹{amount} recorded for {student.name}.")
        return redirect('my_students:fee_report')
    return render(request, 'my_students/fee_add.html', {'student': student, 'settings': get_settings()})

@login_required(login_url='my_students:login')
def fee_delete(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    if request.method == 'POST':
        fee.delete()
        return redirect('my_students:student_list')
    return render(request, 'my_students/fee_delete.html', {'fee': fee, 'settings': get_settings()})

@login_required(login_url='my_students:login')
def receipt_view(request, receipt_no):
    fee = get_object_or_404(Fee, receipt_no=receipt_no)
    return render(request, 'my_students/receipt.html', {'fee': fee, 'settings': get_settings()})

@login_required(login_url='my_students:login')
def fee_report(request):
    fees = Fee.objects.all()

    from_date = request.GET.get('from_date')
    to_date = request.GET.get('to_date')
    payment_mode = request.GET.get('payment_mode')

    if from_date:
        fees = fees.filter(date__gte=parse_date(from_date))
    if to_date:
        fees = fees.filter(date__lte=parse_date(to_date))
    if payment_mode:
        fees = fees.filter(payment_mode=payment_mode)

    fees = fees.order_by('-date', '-id')
    total = fees.aggregate(Sum('amount'))['amount__sum'] or 0

    return render(request, 'my_students/fee_report.html', {
        'fees': fees,
        'total': total,
        'settings': get_settings()
    })

from .models import Settings, Course, Student, Fee, Attendance   # ✅ import Attendance


# -------------------
# ATTENDANCE
# -------------------
@login_required(login_url='my_students:login')
def attendance_mark(request):
    """Mark or update attendance for all students on a selected date."""
    students = Student.objects.all().order_by("name")

    # Get date from GET params, fallback to today
    today = timezone.now().date()
    selected_date = request.GET.get("date")
    date_obj = parse_date(selected_date) if selected_date else today

    if request.method == "POST":
        # Use date from form if provided
        date_str = request.POST.get("date") or str(date_obj)
        date_obj = parse_date(date_str)

        for student in students:
            status = request.POST.get(f"status_{student.id}", "Absent")
            remarks = request.POST.get(f"remarks_{student.id}", "")

            Attendance.objects.update_or_create(
                student=student,
                date=date_obj,
                defaults={
                    "status": status,
                    "remarks": remarks,
                },
            )

        messages.success(request, f"✅ Attendance marked for {date_str}")
        return redirect("my_students:attendance_report")

    # Pre-fill existing attendance if already marked
    existing_records = Attendance.objects.filter(date=date_obj)
    existing_map = {a.student_id: a for a in existing_records}

    return render(request, "my_students/mark_attendance.html", {
        "students": students,
        "selected_date": date_obj,
        "existing_map": existing_map,
        "settings": get_settings(),
    })


from django.db.models import Q

@login_required(login_url='my_students:login')
def attendance_report(request):
    """View attendance records with date filter and student search."""
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    search = request.GET.get("search", "").strip()

    records = Attendance.objects.all().select_related("student")

    # Date filtering
    if from_date:
        records = records.filter(date__gte=from_date)
    if to_date:
        records = records.filter(date__lte=to_date)

    # Search by student name
    if search:
        records = records.filter(
            Q(student__name__icontains=search) 
        )

    records = records.order_by("-date")

    return render(request, "my_students/attendance_report.html", {
        "records": records,
        "from_date": from_date,
        "to_date": to_date,
        "search": search,
        "settings": get_settings(),
    })



