from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_not_required
from django.urls import path
from django.views.generic import TemplateView

from studio import views

urlpatterns = [
    path("", login_not_required(TemplateView.as_view(template_name="home.html")), name="home"),
    path("applications/", views.applications, name="applications"),
    path("applications/new/", views.new_application, name="new_application"),
    path("applications/<int:pk>/", views.plan, name="plan"),
    path("applications/<int:pk>/interview/", views.start_interview, name="start_interview"),
    path("interviews/<int:pk>/", views.interview, name="interview"),
    path("interviews/<int:pk>/grade/", views.grade, name="grade"),
    path("interviews/<int:pk>/results/", views.results, name="results"),
    path("account/login/", auth_views.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("account/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("admin/", admin.site.urls),
]
