from django.urls import include, path

urlpatterns = [
    path("", include("transfers.urls")),
]

# Keep errors outside DRF views (unknown URLs, crashes) in the same JSON envelope.
handler404 = "transfers.exceptions.not_found_view"
handler500 = "transfers.exceptions.server_error_view"
