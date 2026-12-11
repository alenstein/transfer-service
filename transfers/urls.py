from django.urls import path

from transfers import views

urlpatterns = [
    path("health", views.HealthView.as_view()),
    path("transfers", views.TransferCreateView.as_view()),
    path("transfers/<int:pk>", views.TransferDetailView.as_view()),
    path("transfers/<int:pk>/cancel", views.TransferCancelView.as_view()),
    path("customers/<int:pk>/transfers", views.CustomerTransfersView.as_view()),
]
