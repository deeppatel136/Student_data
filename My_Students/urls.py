from django.urls import path
from . import views

app_name = 'my_students'

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),

    # Authentication
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # User Settings
    path('settings/', views.settings_view, name='settings'),

    # Courses
    path('courses/', views.course_list, name='course_list'),
    path('courses/add/', views.course_add, name='course_add'),
    path('courses/<int:pk>/edit/', views.course_edit, name='course_edit'),
    path('courses/<int:pk>/delete/', views.course_delete, name='course_delete'),

    # Students
    path('students/', views.student_list, name='student_list'),
    path('students/add/', views.student_add, name='student_add'),
    path('students/<int:pk>/', views.student_detail, name='student_detail'),
    path('students/<int:pk>/edit/', views.student_edit, name='student_edit'),
    path('students/<int:pk>/delete/', views.student_delete, name='student_delete'),

    # Fees & Receipts
    path('students/<int:student_id>/fees/add/', views.fee_add, name='fee_add'),
    path('fees/<int:pk>/delete/', views.fee_delete, name='fee_delete'),
    path('receipts/<str:receipt_no>/', views.receipt_view, name='receipt_view'),

    # Reports
    path('reports/fees/', views.fee_report, name='fee_report'),

    # Attendance
    path("attendance/mark/", views.attendance_mark, name="mark_attendance"),
    path("attendance_report/", views.attendance_report, name="attendance_report"),
    path("attendance/report/", views.attendance_report, name="attendance_report"),
]
