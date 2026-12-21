"""Ikki xil rendering namunasi.

SSR (server side rendering): HTML serverda tayyorlanadi, brauzer tayyor sahifani oladi.
CSR (client side rendering): server bo'sh sahifa beradi, ma'lumotni JavaScript API'dan oladi.
"""
from django.http import JsonResponse
from django.shortcuts import render

from gym.models import GroupClass


def ssr_page(request):
    items = GroupClass.objects.upcoming()[:12]
    return render(request, "ssr.html", {"items": items})


def csr_page(request):
    return render(request, "csr.html")


def healthz(request):
    """Hosting server tirikligini shu manzil orqali tekshiradi."""
    return JsonResponse({"status": "ok"})
