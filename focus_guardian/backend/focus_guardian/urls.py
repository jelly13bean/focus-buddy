from django.contrib import admin
from django.urls import include, path
from frontend.views import dashboard_view
urlpatterns = [path("admin/", admin.site.urls), path("api/", include("monitoring.urls")), path("", dashboard_view)]
