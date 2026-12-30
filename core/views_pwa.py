"""Progressive Web App endpoints: manifest, service worker, offline page.

The service worker must be served from the site root so it can control every page,
which is why it is a view and not a plain static file.
"""
from django.shortcuts import render


def manifest(request):
    response = render(request, "pwa/manifest.webmanifest", content_type="application/manifest+json")
    response["Cache-Control"] = "public, max-age=3600"
    return response


def service_worker(request):
    response = render(request, "pwa/sw.js", content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"  # browsers must re-check the worker file for updates
    return response


def offline(request):
    return render(request, "pwa/offline.html")
