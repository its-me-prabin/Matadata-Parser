from django.urls import path
from .views import (
    JobUploadView, JobListView, JobStatusView, JobDetailView,
    JobRecordsView, JobExportView, JobCancelView, JobContinueView,
)

urlpatterns = [
    path('',                         JobListView.as_view(),    name='job-list'),
    path('upload/',                  JobUploadView.as_view(),  name='job-upload'),
    path('<uuid:id>/',               JobDetailView.as_view(),  name='job-detail'),
    path('<uuid:id>/status/',        JobStatusView.as_view(),  name='job-status'),
    path('<uuid:id>/records/',       JobRecordsView.as_view(), name='job-records'),
    path('<uuid:id>/export/',        JobExportView.as_view(),  name='job-export'),
    path('<uuid:id>/cancel/',        JobCancelView.as_view(),  name='job-cancel'),
    path('<uuid:id>/continue/',      JobContinueView.as_view(), name='job-continue'),
]
