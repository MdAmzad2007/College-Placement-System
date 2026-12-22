from django.db import models
import re
from django.utils import timezone
from datetime import timedelta

class StudentRegistration(models.Model):
    full_name = models.CharField(max_length=100)
    father_name = models.CharField(max_length=100)
    dob = models.CharField(max_length=20)
    gender = models.CharField(max_length=10)
    email = models.CharField(max_length=100, unique=True)
    mobile = models.CharField(max_length=15, unique=True)
    course = models.CharField(max_length=50)
    address = models.TextField()
    password = models.CharField(max_length=100)
    photo = models.ImageField(upload_to='photos/', null=True, blank=True)
    is_approved = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    email_verified = models.BooleanField(default=False)
    is_document_verified = models.BooleanField(default=False)
    document_verified_at = models.DateTimeField(null=True, blank=True)
    document_verified_by = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return self.full_name

    def get_grad_percent(self):
        try:
            if hasattr(self, 'academicdetails') and self.academicdetails:
                txt = str(self.academicdetails.graduation_per)
                nums = re.findall(r'\d+\.?\d*', txt)
                return int(float(nums[0])) if nums else 0
        except:
            return 0
        return 0

    def get_course_category(self):
        TECHNICAL_COURSES = ['B.Tech CSE', 'BCA', 'B.Sc Computer Science', 'MCA', 'Diploma in Computer Science']
        if self.course in TECHNICAL_COURSES:
            return 'Technical'
        return 'Non-Technical'

class AcademicDetails(models.Model):
    student = models.OneToOneField(StudentRegistration, on_delete=models.CASCADE, related_name='academicdetails')
    tenth_per = models.CharField(max_length=10)
    twelfth_per = models.CharField(max_length=10)
    passing_year_10 = models.CharField(max_length=10)
    passing_year_12 = models.CharField(max_length=10)
    graduation_per = models.CharField(max_length=10)
    graduation_year = models.CharField(max_length=10)
    skills = models.CharField(max_length=200, blank=True)
    project_title = models.CharField(max_length=200, blank=True)
    project_desc = models.TextField(blank=True)
    resume = models.FileField(upload_to='resumes/', null=True, blank=True)
    project_file = models.FileField(upload_to='projects/', null=True, blank=True)
    is_academic_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Academic - {self.student.full_name}"

class Company(models.Model):
    CATEGORY_CHOICES = [('Technical', 'Technical'), ('Non-Technical', 'Non-Technical')]
    company_name = models.CharField(max_length=100)
    job_role = models.CharField(max_length=100)
    package = models.CharField(max_length=50)
    min_percentage = models.IntegerField(default=60)
    drive_date = models.DateField(null=True, blank=True)
    location = models.CharField(max_length=100, default="On Campus")
    meet_link = models.URLField(blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='Technical')
    description = models.TextField(blank=True)
    vacancies = models.IntegerField(default=1)
    last_date_to_apply = models.DateField(null=True, blank=True)

    class Meta:
        unique_together = ('company_name', 'job_role')

    def __str__(self):
        return self.company_name


class PlacementApplication(models.Model):
    STATUS_CHOICES = [('Applied','Applied'),('Shortlisted','Shortlisted'),('Interview','Interview'),('Selected','Selected'),('Rejected','Rejected')]
    student = models.ForeignKey(StudentRegistration, on_delete=models.CASCADE)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='applications')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Applied')
    applied_at = models.DateTimeField(auto_now_add=True)

    # Offer Letter ke naye form fields (file/PDF hata diya)
    offer_package = models.CharField(max_length=50, blank=True)
    offer_joining_date = models.DateField(null=True, blank=True)
    offer_location = models.CharField(max_length=100, blank=True)
    offer_remarks = models.TextField(blank=True)
    offer_uploaded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('student', 'company')

    def __str__(self):
        return f"{self.student} - {self.company}"


class InterviewSchedule(models.Model):
    application = models.OneToOneField(PlacementApplication, on_delete=models.CASCADE, related_name='interview_schedule')
    interview_date = models.DateField()
    interview_time = models.TimeField()
    venue = models.CharField(max_length=200)
    mode = models.CharField(max_length=20, choices=[('On Campus','On Campus'),('Online','Online'),('Off Campus','Off Campus')], default='On Campus')
    meeting_link = models.URLField(blank=True, null=True)
    instructions = models.TextField(blank=True)
    scheduled_at = models.DateTimeField(auto_now_add=True)
    is_confirmed = models.BooleanField(default=False)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    is_declined = models.BooleanField(default=False)
    declined_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Interview - {self.application.student.full_name}"

class ChatMessage(models.Model):
    student = models.ForeignKey(StudentRegistration, on_delete=models.CASCADE)
    sender = models.CharField(max_length=10)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

class Notification(models.Model):
    student = models.ForeignKey(StudentRegistration, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    link = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-created_at']

class PasswordResetOTP(models.Model):
    student = models.ForeignKey(StudentRegistration, on_delete=models.CASCADE, related_name='otps')
    email = models.EmailField()
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(minutes=10)
        super().save(*args, **kwargs)