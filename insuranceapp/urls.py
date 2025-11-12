from django.urls import path
from . import views

urlpatterns = [
    # Public
    path('',views.landing,name='landing'),
    path('login/',  views.user_login,  name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Admin module
    path('admin_dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('agents/add/', views.add_agent, name='add_agent'),
    path('agents/', views.view_agents, name='view_agents'),
    path('agents/edit/<int:agent_id>/', views.edit_agent, name='edit_agent'),
    path('agents/delete/<int:agent_id>/', views.delete_agent, name='delete_agent'),
    path('campaigns/add/', views.add_campaign, name='add_campaign'),
    path('campaigns/', views.view_campaigns, name='view_campaigns'),
    path('campaigns/edit/<int:campaign_id>/', views.edit_campaign, name='edit_campaign'),
    path('campaigns/delete/<int:campaign_id>/', views.delete_campaign, name='delete_campaign'),
    path('clients/',  views.admin_view_clients,  name='admin_view_clients'),


#    Agent module 
    path('dashboard/',views.agent_dashboard,name='agent_dashboard'),
path('agent/campaigns/', views.assigned_campaigns, name='assigned_campaigns'),
    path("campaign/<int:campaign_id>/add-client/", views.add_client, name="add_client"),

    path('agent/clients/',  views.agent_view_clients,  name='agent_view_clients'),
    path("client/<int:client_id>/edit/", views.edit_client, name="edit_client"),
    path('client/<int:client_id>/details/', views.view_client_details,name='view_client_details'),

    path('clients/delete/<int:pk>/',views.delete_client,name='delete_client'),

    path('profile/',  views.view_profile,name='view_profile'),
    path('profile/edit/',views.edit_profile,name='edit_profile'),
    path('password/', views.reset_password, name='reset_password'),

    path("validate-client-email/", views.validate_client_email, name="validate_client_email"),
path("check-email/", views.check_email, name="check_email"),
path('client/<int:pk>/', views.client_detail, name='client_detail')


]
