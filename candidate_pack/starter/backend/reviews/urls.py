from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health),
    path("import", views.import_reviews),
    path("jobs/<int:job_id>", views.job_status),
    path("export/labels.csv", views.export_labels),
    path("overview", views.overview),
    path("themes", views.theme_list),
    path("themes/<int:theme_id>", views.theme_detail),
    path("reviews", views.ReviewListView.as_view()),
    path("trends", views.trends),
]
