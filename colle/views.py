from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import (
    StudentRegistration, AcademicDetails, Company, PlacementApplication,
    ChatMessage, InterviewSchedule, Notification
)
from django.db.models import Q, Count
from django.contrib.auth.hashers import make_password, check_password
from django.core.mail import send_mail
from django.conf import settings
from django.core.paginator import Paginator
from django.http import HttpResponse
import base64, re, csv
from django.core.files.base import ContentFile
from django.utils import timezone

def is_college_or_admin(request):
    return request.session.get('is_college') or request.session.get('is_admin')

def verify_student_password(user, raw_password):
    stored = user.password or ""
    if stored.startswith(('pbkdf2_', 'argon2$', 'bcrypt')):
        return check_password(raw_password, stored)
    if stored == raw_password:
        user.password = make_password(raw_password)
        user.save(update_fields=['password'])
        return True
    return False

def create_notification(student, title, message, link=""):
    Notification.objects.create(student=student, title=title, message=message, link=link)

def get_student(request):
    return StudentRegistration.objects.get(id=request.session['student_id'])

def index_view(request):
    if request.method == 'POST':
        role = request.POST.get('user_type', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        password = request.POST.get('password', '').strip()

        if role == 'Student':
            user = StudentRegistration.objects.filter(mobile=mobile).first()
            if not user:
                messages.error(request, "Mobile number register nahi hai")
                return render(request, 'index.html')
            if not verify_student_password(user, password):
                messages.error(request, "Password galat hai")
                return render(request, 'index.html')
            if not getattr(user, 'is_active', True):
                messages.error(request, "Account disabled hai")
                return render(request, 'index.html')
            request.session['student_id'] = user.id
            request.session['student_name'] = user.full_name
            return redirect('/home/')

        elif role == 'College':
            if mobile.lower() == 'college' and password == 'college123':
                request.session['is_college'] = True
                return redirect('/college-home/')
            else:
                messages.error(request, "College ID: college / Pass: college123")

        elif role == 'Admin':
            if mobile.lower() == 'admin' and password == 'admin123':
                request.session['is_admin'] = True
                return redirect('/admin-dashboard/')
            else:
                messages.error(request, "Admin ID: admin / Pass: admin123")

    return render(request, 'index.html')

def home_view(request):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    academic = AcademicDetails.objects.filter(student=student).first()
    my_category = student.get_course_category()
    companies_qs = Company.objects.filter(category=my_category).order_by('-id')
    paginator = Paginator(companies_qs, 10)
    companies = paginator.get_page(request.GET.get('page'))
    my_apps = PlacementApplication.objects.filter(student=student).select_related('company').order_by('-id')
    applied_ids = list(my_apps.values_list('company_id', flat=True))
    unread_notifications = Notification.objects.filter(student=student, is_read=False).count()
    return render(request, 'student_home.html', {
        'student': student,
        'academic': academic,
        'companies': companies,
        'applications': my_apps,
        'applied_ids': applied_ids,
        'applied_company_ids': applied_ids,
        'my_category': my_category,
        'notifications_count': unread_notifications,
        'unread_notifications': unread_notifications,
    })

def academy_view(request):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    if request.method == 'POST':
        obj, created = AcademicDetails.objects.get_or_create(student=student)
        obj.tenth_per = request.POST.get('tenth_per', '').replace('%', '').strip()
        obj.twelfth_per = request.POST.get('twelfth_per', '').replace('%', '').strip()
        obj.passing_year_10 = request.POST.get('passing_year_10')
        obj.passing_year_12 = request.POST.get('passing_year_12')
        obj.graduation_per = request.POST.get('graduation_per', '').replace('%', '').strip()
        obj.graduation_year = request.POST.get('graduation_year')
        obj.skills = request.POST.get('skills')
        obj.project_title = request.POST.get('project_title')
        obj.project_desc = request.POST.get('project_desc')
        if 'resume' in request.FILES:
            obj.resume = request.FILES['resume']
        if 'project_file' in request.FILES:
            obj.project_file = request.FILES['project_file']
        obj.save()
        messages.success(request, "Academy Details Saved!")
        return redirect('/home/')
    academic = AcademicDetails.objects.filter(student=student).first()
    return render(request, 'academy.html', {'student': student, 'academic': academic})

def newuser_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        mobile = request.POST.get('mobile', '').strip()
        if request.POST.get('password') != request.POST.get('confirm_password'):
            messages.error(request, "Passwords do not match.")
            return render(request, 'newuser.html')
        if StudentRegistration.objects.filter(email=email).exists():
            messages.error(request, f"This email {email} is already registered!")
            return render(request, 'newuser.html')
        if StudentRegistration.objects.filter(mobile=mobile).exists():
            messages.error(request, f"This mobile {mobile} is already registered!")
            return render(request, 'newuser.html')
        photo_file = request.FILES.get('photo')
        live_photo_data = request.POST.get('live_photo')
        if live_photo_data and not photo_file:
            try:
                format, imgstr = live_photo_data.split(';base64,')
                ext = format.split('/')[-1]
                photo_file = ContentFile(base64.b64decode(imgstr), name=f"live_{request.POST.get('full_name')}.{ext}")
            except:
                pass
        StudentRegistration.objects.create(
            full_name=request.POST.get('full_name'), father_name=request.POST.get('father_name'),
            dob=request.POST.get('dob'), gender=request.POST.get('gender'), email=email,
            mobile=mobile, course=request.POST.get('course'),
            address=request.POST.get('address'), password=make_password(request.POST.get('password')),
            photo=photo_file, is_active=True
        )
        messages.success(request, "Registration Successful! Please Login")
        return redirect('/')
    return render(request, 'newuser.html')

def forget_view(request):
    if request.method == 'POST':
        mobile = (request.POST.get('mobile') or request.POST.get('username', '')).strip()
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()

        if not mobile or not new_password or not confirm_password:
            messages.error(request, "All fields are required.")
            return render(request, 'forget.html')

        if new_password != confirm_password:
            messages.error(request, "Password and Confirm Password do not match.")
            return render(request, 'forget.html')

        if len(new_password) < 6:
            messages.error(request, "Password must be at least 6 characters long.")
            return render(request, 'forget.html')

        user = StudentRegistration.objects.filter(mobile=mobile).first()

        if user:
            user.password = make_password(new_password)
            user.save(update_fields=['password'])
            messages.success(request, "Password reset successful! Please login with your new password.")
            return redirect('/')
        else:
            messages.error(request, "This mobile number was not found in our database.")

    return render(request, 'forget.html')

def logout_view(request):
    request.session.flush()
    return redirect('/')

def edit_profile_view(request):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    if request.method == 'POST':
        student.full_name = request.POST.get('full_name', student.full_name)
        student.father_name = request.POST.get('father_name', student.father_name)
        student.dob = request.POST.get('dob', student.dob)
        student.gender = request.POST.get('gender', student.gender)
        student.mobile = request.POST.get('mobile', student.mobile)
        student.course = request.POST.get('course', student.course)
        student.address = request.POST.get('address', student.address)
        if 'photo' in request.FILES and request.FILES['photo']:
            student.photo = request.FILES['photo']
        new_password = request.POST.get('new_password', '').strip()
        confirm_password = request.POST.get('confirm_password', '').strip()
        if new_password:
            if new_password != confirm_password:
                messages.error(request, "Passwords do not match.")
                return render(request, 'edit_profile.html', {'student': student})
            student.password = make_password(new_password)
        student.save()
        request.session['student_name'] = student.full_name
        messages.success(request, "Profile Updated Successfully!")
        return redirect('/home/')
    return render(request, 'edit_profile.html', {'student': student})

def apply_company_view(request, company_id):
    student_id = request.session.get('student_id')
    if not student_id:
        return redirect('/')
    student = StudentRegistration.objects.get(id=student_id)
    company = get_object_or_404(Company, id=company_id)
    academic_check = AcademicDetails.objects.filter(student=student).first()
    if not academic_check or not academic_check.graduation_per or not academic_check.tenth_per:
        messages.error(request, "Please fill in your Academy Details first. You can apply to a company only after that!")
        return redirect('/academy/')
    if company.category != student.get_course_category():
        messages.error(request, f"This company is for {company.category} students only.")
        return redirect('/home/')
    if PlacementApplication.objects.filter(student=student, company=company).exists():
        messages.error(request, "You have already applied!")
        return redirect('/home/')
    try:
        academic = AcademicDetails.objects.get(student=student)
        text = str(academic.graduation_per)
        num = re.findall(r'\d+\.?\d*', text)
        grad_per = int(float(num[0])) if num else 0
    except:
        grad_per = 0
    if grad_per < company.min_percentage:
        messages.error(request, f"Eligibility failed! {company.min_percentage}% is required, your percentage is {grad_per}%")
        return redirect('/home/')
    PlacementApplication.objects.create(student=student, company=company, status='Applied')
    messages.success(request, f"Successfully applied to {company.company_name}!")
    return redirect('/home/')

def schedule_interview_view(request, app_id):
    if not is_college_or_admin(request):
        return redirect('/')
    app = get_object_or_404(PlacementApplication, id=app_id)
    if request.method == 'POST':
        schedule, created = InterviewSchedule.objects.update_or_create(
            application=app,
            defaults={'interview_date': request.POST.get('interview_date'), 'interview_time': request.POST.get('interview_time'),
                      'venue': request.POST.get('venue'), 'mode': request.POST.get('mode'),
                      'meeting_link': request.POST.get('meeting_link') or None, 'instructions': request.POST.get('instructions')}
        )
        app.status = 'Interview'
        app.save()
        create_notification(student=app.student, title=f"Interview Scheduled - {app.company.company_name}",
            message=f"Your interview for {app.company.company_name} ({app.company.job_role}) is on {schedule.interview_date} at {schedule.interview_time}. Venue: {schedule.venue}",
            link=f"/interview-detail/{app.id}/")
        messages.success(request, f"Interview Scheduled for {app.student.full_name} - {app.company.company_name}")
        return redirect(f'/company/{app.company.id}/applications/')
    existing = InterviewSchedule.objects.filter(application=app).first()
    return render(request, 'schedule_interview.html', {'app': app, 'existing': existing})

def student_interview_detail_view(request, app_id):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    app = get_object_or_404(PlacementApplication, id=app_id, student=student)
    schedule = get_object_or_404(InterviewSchedule, application=app)
    return render(request, 'interview_detail.html', {'app': app, 'schedule': schedule, 'student': student})

def college_interview_detail_view(request, app_id):
    if not is_college_or_admin(request):
        return redirect('/')
    app = get_object_or_404(PlacementApplication, id=app_id)
    schedule = get_object_or_404(InterviewSchedule, application=app)
    return render(request, 'college_interview_detail.html', {'app': app, 'schedule': schedule})

def confirm_interview_view(request, app_id):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    app = get_object_or_404(PlacementApplication, id=app_id, student=student)
    schedule = get_object_or_404(InterviewSchedule, application=app)
    if not schedule.is_confirmed:
        schedule.is_confirmed = True; schedule.is_declined = False; schedule.confirmed_at = timezone.now(); schedule.save()
        messages.success(request, "Interview Confirmed! The college has been notified that you will attend.")
    return redirect(f'/interview-detail/{app.id}/')

def decline_interview_view(request, app_id):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    app = get_object_or_404(PlacementApplication, id=app_id, student=student)
    schedule = get_object_or_404(InterviewSchedule, application=app)
    if not schedule.is_declined:
        schedule.is_declined = True; schedule.is_confirmed = False; schedule.declined_at = timezone.now(); schedule.save()
        messages.success(request, "You have declined the interview. The college has been notified.")
    return redirect(f'/interview-detail/{app.id}/')

def college_confirmed_list_view(request, company_id):
    if not is_college_or_admin(request):
        return redirect('/')
    company = get_object_or_404(Company, id=company_id)
    confirmed_apps = PlacementApplication.objects.filter(
        company=company, interview_schedule__is_confirmed=True
    ).select_related('student')
    declined_apps = PlacementApplication.objects.filter(
        company=company, interview_schedule__is_declined=True
    ).select_related('student')
    pending_apps = PlacementApplication.objects.filter(
        company=company, status='Interview',
        interview_schedule__is_confirmed=False,
        interview_schedule__is_declined=False
    ).select_related('student')
    return render(request, 'college_confirmed_list.html', {
        'company': company,
        'confirmed_apps': confirmed_apps,
        'declined_apps': declined_apps,
        'pending_apps': pending_apps
    })

def college_home_view(request):
    if not is_college_or_admin(request):
        return redirect('/')
    companies = Company.objects.all().order_by('-id')
    for c in companies:
        c.total_apps = c.applications.count()
    applications = PlacementApplication.objects.all().select_related('student', 'company').order_by('-id')
    q = request.GET.get('q', '').strip()
    min_per = request.GET.get('min_per', '')
    company_id = request.GET.get('company_id', '')
    if company_id:
        applications = applications.filter(company_id=company_id)
    if q:
        applications = applications.filter(Q(student__full_name__icontains=q) | Q(student__email__icontains=q) | Q(student__course__icontains=q) | Q(student__academicdetails__skills__icontains=q) | Q(student__academicdetails__project_title__icontains=q) | Q(student__academicdetails__project_desc__icontains=q))
    if min_per:
        try:
            min_val = int(min_per)
            ids = [app.id for app in applications if app.student.get_grad_percent() >= min_val]
            applications = applications.filter(id__in=ids)
        except:
            pass
    paginator = Paginator(applications, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    selected_company = Company.objects.filter(id=company_id).first() if company_id else None
    return render(request, 'college_home.html', {'companies': companies, 'applications': page_obj, 'page_obj': page_obj, 'q': q, 'min_per': min_per, 'selected_company': selected_company})

def college_dashboard_view(request):
    return college_home_view(request)

def add_company_view(request):
    if not is_college_or_admin(request):
        return redirect('/')
    if request.method == 'POST':
        c_name = request.POST.get('company_name', '').strip()
        j_role = request.POST.get('job_role', '').strip()
        if Company.objects.filter(company_name__iexact=c_name, job_role__iexact=j_role).exists():
            messages.error(request, f"{c_name} - {j_role} already exists! Cannot add duplicate.")
            return redirect('/college-home/')
        min_per = request.POST.get('min_percentage') or 60
        try:
            min_per = int(min_per)
        except:
            min_per = 60
        Company.objects.create(company_name=c_name, job_role=j_role, package=request.POST.get('package'), min_percentage=min_per,
            drive_date=request.POST.get('drive_date') or None, location=request.POST.get('location') or 'On Campus',
            meet_link=request.POST.get('meet_link') or '', category=request.POST.get('category') or 'Technical',
            description=request.POST.get('description') or '', vacancies=request.POST.get('vacancies') or 1, last_date_to_apply=request.POST.get('last_date_to_apply') or None)
        messages.success(request, "Company Added Successfully!")
        return redirect('/college-home/')
    return render(request, 'add_company.html')

def edit_company_view(request, company_id):
    if not is_college_or_admin(request):
        return redirect('/')
    company = get_object_or_404(Company, id=company_id)
    if request.method == 'POST':
        company.company_name = request.POST.get('company_name', company.company_name)
        company.job_role = request.POST.get('job_role', company.job_role)
        company.package = request.POST.get('package', company.package)
        company.min_percentage = request.POST.get('min_percentage') or company.min_percentage
        company.drive_date = request.POST.get('drive_date') or None
        company.location = request.POST.get('location') or 'On Campus'
        company.meet_link = request.POST.get('meet_link') or ''
        company.category = request.POST.get('category') or 'Technical'
        company.description = request.POST.get('description') or ''
        company.vacancies = request.POST.get('vacancies') or 1
        company.last_date_to_apply = request.POST.get('last_date_to_apply') or None
        company.save()
        messages.success(request, f"{company.company_name} Updated Successfully!")
        return redirect('/college-home/')
    return render(request, 'edit_company.html', {'company': company})

def delete_company_view(request, company_id):
    if not is_college_or_admin(request):
        return redirect('/')
    company = get_object_or_404(Company, id=company_id)
    name = company.company_name
    company.delete()
    messages.success(request, f"{name} Deleted Successfully!")
    return redirect('/college-home/')

def update_status_view(request, app_id, new_status):
    if not is_college_or_admin(request):
        return redirect('/')
    app = get_object_or_404(PlacementApplication, id=app_id)
    if new_status not in ['Applied', 'Shortlisted', 'Interview', 'Selected', 'Rejected']:
        return redirect('/college-home/')
    app.status = new_status
    app.save()
    create_notification(student=app.student, title=f"Application Update - {app.company.company_name}",
        message=f"Your application status for {app.company.company_name} ({app.company.job_role}) is now: {new_status}", link="/home/")
    messages.success(request, f"Status changed to {new_status}")
    return redirect(request.META.get('HTTP_REFERER', '/college-home/'))

def bulk_update_status_view(request):
    if not is_college_or_admin(request):
        return redirect('/')
    if request.method == 'POST':
        app_ids = request.POST.getlist('app_ids') or request.POST.getlist('application_ids')
        new_status = request.POST.get('bulk_status') or request.POST.get('new_status')
        if not app_ids:
            messages.error(request, "Please select at least one application.")
            return redirect(request.META.get('HTTP_REFERER', '/college-home/'))
        if new_status not in ['Shortlisted', 'Rejected', 'Selected', 'Applied']:
            messages.error(request, "Invalid status selected.")
            return redirect(request.META.get('HTTP_REFERER', '/college-home/'))
        apps = PlacementApplication.objects.filter(id__in=app_ids).select_related('student', 'company')
        for app in apps:
            app.status = new_status; app.save()
            create_notification(student=app.student, title=f"Application Update - {app.company.company_name}",
                message=f"Your application status for {app.company.company_name} is now: {new_status}", link="/home/")
        messages.success(request, f"{apps.count()} applications updated to {new_status}")
    return redirect(request.META.get('HTTP_REFERER', '/college-home/'))

def view_company_applications_view(request, company_id):
    if not is_college_or_admin(request):
        return redirect('/')
    company = get_object_or_404(Company, id=company_id)
    applications = PlacementApplication.objects.filter(company=company).select_related('student').order_by('-id')
    paginator = Paginator(applications, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'view_applications.html', {'company': company, 'applications': page_obj, 'page_obj': page_obj})

def dashboard_view(request):
    if not is_college_or_admin(request):
        return redirect('/')
    total_students = StudentRegistration.objects.count()
    total_companies = Company.objects.count()
    total_applications = PlacementApplication.objects.count()
    total_selected = PlacementApplication.objects.filter(status='Selected').count()
    total_interview = PlacementApplication.objects.filter(status='Interview').count()
    total_shortlisted = PlacementApplication.objects.filter(status='Shortlisted').count()
    verified_students = StudentRegistration.objects.filter(is_document_verified=True).count()
    status_data = list(PlacementApplication.objects.values('status').annotate(count=Count('id')).order_by('status'))
    category_data = list(Company.objects.values('category').annotate(count=Count('id')).order_by('category'))
    top_companies = Company.objects.annotate(total_apps=Count('applications')).order_by('-total_apps')[:5]
    return render(request, 'dashboard.html', {'total_students': total_students, 'total_companies': total_companies, 'total_applications': total_applications, 'total_selected': total_selected, 'total_interview': total_interview, 'total_shortlisted': total_shortlisted, 'verified_students': verified_students, 'status_data': status_data, 'category_data': category_data, 'top_companies': top_companies})

def selected_students_view(request):
    if not is_college_or_admin(request):
        return redirect('/')
    selected_apps = PlacementApplication.objects.filter(status='Selected').select_related('student', 'company').order_by('-applied_at')
    paginator = Paginator(selected_apps, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'selected_students.html', {'applications': page_obj, 'page_obj': page_obj})

def export_applications_csv(request):
    if not is_college_or_admin(request):
        return redirect('/')
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="placement_applications.csv"'
    writer = csv.writer(response)
    writer.writerow(['Student Name', 'Email', 'Course', 'Category', 'Company', 'Job Role', 'Status', 'Applied At'])
    apps = PlacementApplication.objects.select_related('student', 'company').order_by('-applied_at')
    for app in apps:
        writer.writerow([app.student.full_name, app.student.email, app.student.course, app.student.get_course_category(), app.company.company_name, app.company.job_role, app.status, app.applied_at.strftime('%d-%m-%Y %H:%M')])
    return response

def notifications_view(request):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    notifications = Notification.objects.filter(student=student).order_by('-created_at')
    paginator = Paginator(notifications, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'notifications.html', {'student': student, 'notifications': page_obj, 'page_obj': page_obj})

def mark_notification_read_view(request, notification_id):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    notif = get_object_or_404(Notification, id=notification_id, student=student)
    notif.is_read = True; notif.save(update_fields=['is_read'])
    return redirect(notif.link or '/notifications/')

def mark_all_notifications_read_view(request):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    Notification.objects.filter(student=student, is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read")
    return redirect('/notifications/')

def upload_offer_letter_view(request, app_id):
    if not is_college_or_admin(request):
        return redirect('/')
    app = get_object_or_404(PlacementApplication, id=app_id)
    if request.method == 'POST':
        app.offer_package = request.POST.get('offer_package', '').strip() or app.company.package
        app.offer_joining_date = request.POST.get('offer_joining_date') or None
        app.offer_location = request.POST.get('offer_location', '').strip() or app.company.location
        app.offer_remarks = request.POST.get('offer_remarks', '').strip()
        app.offer_uploaded_at = timezone.now()
        app.status = 'Selected'
        app.save()
        create_notification(
            student=app.student,
            title=f"Offer Letter - {app.company.company_name}",
            message=f"Congratulations! You are selected in {app.company.company_name} ({app.company.job_role}) with package {app.offer_package}. Joining Date: {app.offer_joining_date}. Please check your applications.",
            link=f"/offer-letter/{app.id}/"
        )
        messages.success(request, f"Offer Details saved for {app.student.full_name}")
        return redirect(f'/company/{app.company.id}/applications/')
    return render(request, 'upload_offer.html', {'app': app})

def offer_letter_view(request, app_id):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    app = get_object_or_404(PlacementApplication, id=app_id, student=student)
    if app.status != 'Selected':
        messages.error(request, "Offer Letter abhi available nahi hai.")
        return redirect('/home/')
    return render(request, 'offer_view.html', {'app': app, 'student': student})

def verify_student_document_view(request, student_id):
    if not is_college_or_admin(request):
        return redirect('/')
    student = get_object_or_404(StudentRegistration, id=student_id)
    student.is_document_verified = not student.is_document_verified
    student.document_verified_at = timezone.now() if student.is_document_verified else None
    student.document_verified_by = 'admin' if student.is_document_verified else ''
    student.save()
    create_notification(student=student, title="Document Verification Update",
        message="Your documents have been verified by the college." if student.is_document_verified else "Your document verification has been revoked. Please contact college.", link="/home/")
    status_text = "Verified" if student.is_document_verified else "Unverified"
    messages.success(request, f"{student.full_name} documents are now {status_text}")
    return redirect('/admin-dashboard/')

def admin_login_view(request):
    if request.method == 'POST':
        if request.POST.get('username') == 'admin' and request.POST.get('password') == 'admin123':
            request.session['is_admin'] = True
            return redirect('/admin-dashboard/')
    return render(request, 'admin_login.html')

def admin_dashboard_view(request):
    if not request.session.get('is_admin'):
        return redirect('/')
    q = request.GET.get('q', '').strip()
    students = StudentRegistration.objects.all().order_by('-id')
    if q:
        students = students.filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(course__icontains=q))
    total = StudentRegistration.objects.count()
    paginator = Paginator(students, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'admin_home.html', {'students': page_obj, 'page_obj': page_obj, 'total': total, 'q': q})

def toggle_student_active_view(request, id):
    if not request.session.get('is_admin'):
        return redirect('/')
    student = get_object_or_404(StudentRegistration, id=id)
    student.is_active = not student.is_active; student.save()
    if student.is_active:
        messages.success(request, f"{student.full_name} has been activated")
    else:
        messages.success(request, f"{student.full_name} has been deactivated")
    return redirect('/admin-dashboard/')

def delete_student_view(request, id):
    return toggle_student_active_view(request, id)

def admin_logout_view(request):
    request.session.flush()
    return redirect('/')

def college_login_view(request):
    if request.method == 'POST':
        if request.POST.get('username') == 'college' and request.POST.get('password') == 'college123':
            request.session['is_college'] = True
            return redirect('/college-home/')
    return render(request, 'college_login.html')

def college_logout_view(request):
    request.session.flush()
    return redirect('/')

def chat_view(request, company_id):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    company = Company.objects.filter(id=company_id).first() or Company.objects.first()
    if request.method == 'POST':
        msg_text = request.POST.get('message', '').strip()
        if msg_text:
            ChatMessage.objects.create(student=student, sender='student', message=msg_text)
        return redirect(f'/chat/{company_id}/')
    msgs = ChatMessage.objects.filter(student=student).order_by('created_at')
    return render(request, 'chat.html', {'student': student, 'company': company, 'msgs': msgs})

def chat_list_view(request):
    if 'student_id' not in request.session:
        return redirect('/')
    student = get_student(request)
    applications = PlacementApplication.objects.filter(student=student).order_by('-id')
    return render(request, 'chat_list.html', {'applications': applications})

def college_chat_view(request, student_id):
    if not is_college_or_admin(request):
        return redirect('/')
    student = get_object_or_404(StudentRegistration, id=student_id)
    if request.method == 'POST':
        msg_text = request.POST.get('message', '').strip()
        if msg_text:
            ChatMessage.objects.create(student=student, sender='college', message=msg_text)
        return redirect(f'/college-chat/{student_id}/')
    msgs = ChatMessage.objects.filter(student=student).order_by('created_at')
    return render(request, 'chat.html', {'student': student, 'company': Company.objects.first(), 'msgs': msgs})