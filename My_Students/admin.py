from django.contrib import admin
from .models import Settings, Course, Student, Fee

@admin.register(Settings)
class SettingsAdmin(admin.ModelAdmin):
    list_display = ('institute_name',)

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name','price')

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name','phone','email','admission_date')

@admin.register(Fee)
class FeeAdmin(admin.ModelAdmin):
    list_display = ('student','amount','date','receipt_no')
