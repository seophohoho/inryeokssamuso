from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("common.urls")),
    path("api/v1/", include("accounts.urls")),
    path("api/v1/", include("technologies.urls")),
    path("api/v1/", include("profiles.urls")),
    path("api/v1/", include("recruitment.urls")),
    path("api/v1/", include("matching.urls")),
    path("api/v1/", include("notifications.urls")),
    path("api/v1/", include("metaverse.urls")),
    path("api/v1/", include("recommendations.urls")),
    path("api/v1/", include("agent.urls")),
    path("api/v1/", include("activity.urls")),
    path("api/v1/", include("collection.urls")),
    path("api/v1/", include("github_data.urls")),
    path("api/v1/", include("contests.urls")),
    path("api/v1/", include("analytics.urls")),
    path("internal/v1/", include("metaverse.internal_urls")),
]
