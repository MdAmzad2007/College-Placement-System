from django.contrib import admin
from .models import StudentRegistration, AcademicDetails, Company, PlacementApplication, ChatMessage

# 1. Student Registration - jo login karta hai
@admin.register(StudentRegistration)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'email', 'mobile', 'course')
    search_fields = ('full_name', 'email')

# 2. Academy Details - Resume + Project File
@admin.register(AcademicDetails)
class AcademicAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'tenth_per', 'twelfth_per', 'graduation_per', 'skills')
    list_filter = ('graduation_year',)

# 3. Company - jo college add karta hai
@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('id', 'company_name', 'job_role', 'package', 'min_percentage', 'drive_date')
    search_fields = ('company_name',)

# 4. Placement Application - kisne kahan apply kiya
@admin.register(PlacementApplication)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'company', 'status', 'applied_at')
    list_filter = ('status',)

# 5. Chat Message - chat history
@admin.register(ChatMessage)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'sender', 'message', 'created_at')