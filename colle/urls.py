from django.urls import path
from . import views

urlpatterns = [
    path('', views.index_view, name='index'),
    path('home/', views.home_view, name='home'),
    path('academy/', views.academy_view, name='academy'),
    path('newuser/', views.newuser_view, name='newuser'),
    path('forget/', views.forget_view, name='forget'),
    path('logout/', views.logout_view, name='logout'),

    # ===== FEATURE 2: PROFILE EDIT =====
    path('edit-profile/', views.edit_profile_view, name='edit_profile'),

    path('apply/<int:company_id>/', views.apply_company_view, name='apply_company'),
    path('update-status/<int:app_id>/<str:new_status>/', views.update_status_view, name='update_status'),

    # ===== FEATURE 2: BULK ACTION =====
    path('bulk-update/', views.bulk_update_status_view, name='bulk_update_status'),

    # ===== INTERVIEW SCHEDULE FEATURE - 3 ROUTES =====
    path('schedule-interview/<int:app_id>/', views.schedule_interview_view, name='schedule_interview'),
    path('interview-detail/<int:app_id>/', views.student_interview_detail_view, name='interview_detail'),
    path('college-interview-detail/<int:app_id>/', views.college_interview_detail_view, name='college_interview_detail'),

    # ===== CONFIRM FEATURE =====
    path('confirm-interview/<int:app_id>/', views.confirm_interview_view, name='confirm_interview'),
    path('decline-interview/<int:app_id>/', views.decline_interview_view, name='decline_interview'),
    path('confirmed-list/<int:company_id>/', views.college_confirmed_list_view, name='confirmed_list'),

    # ===== FEATURE 5: OFFER LETTER =====
    path('upload-offer/<int:app_id>/', views.upload_offer_letter_view, name='upload_offer_letter'),

    # ===== FEATURE 4: NOTIFICATIONS =====
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read_view, name='mark_all_notifications_read'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read_view, name='mark_notification_read'),

    # Chat
    path('chat/<int:company_id>/', views.chat_view, name='chat'),
    path('chat-list/', views.chat_list_view, name='chat_list'),
    path('college-chat/<int:student_id>/', views.college_chat_view, name='college_chat'),

    # Admin / College Login
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-home/', views.admin_dashboard_view, name='admin_home'),
    path('toggle-student/<int:id>/', views.toggle_student_active_view, name='toggle_student'),
    path('admin-logout/', views.admin_logout_view, name='admin_logout'),
    path('college-login/', views.college_login_view, name='college_login'),
    path('college-home/', views.college_home_view, name='college_home'),
    path('college-dashboard/', views.college_dashboard_view, name='college_dashboard'),
    path('add-company/', views.add_company_view, name='add_company'),

    # ===== FEATURE 2: EDIT / DELETE COMPANY =====
    path('edit-company/<int:company_id>/', views.edit_company_view, name='edit_company'),
    path('delete-company/<int:company_id>/', views.delete_company_view, name='delete_company'),

    path('college-logout/', views.college_logout_view, name='college_logout'),

    # ===== FEATURE 3: DASHBOARD / REPORTS =====
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('selected-students/', views.selected_students_view, name='selected_students'),
    path('export-csv/', views.export_applications_csv, name='export_csv'),

    # ===== FEATURE 5: DOCUMENT VERIFICATION =====
    path('verify-document/<int:student_id>/', views.verify_student_document_view, name='verify_document'),
    path('verify-documents/<int:student_id>/', views.verify_student_document_view, name='verify_documents'),

    # View Applications
    path('company/<int:company_id>/applications/', views.view_company_applications_view, name='view_company_apps'),
    path('offer-letter/<int:app_id>/', views.offer_letter_view, name='offer_letter_view'),
    
]