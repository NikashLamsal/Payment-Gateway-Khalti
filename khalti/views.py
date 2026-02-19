from django.shortcuts import render , redirect
from django.conf import settings
import requests
from .models import Order

# Create your views here.
def initiate_payment(request):
    order = Order.objects.create(
        product_name="Test Product",
        amount=1000, 
    )

    payload = {
        "return_url": "http://127.0.0.1:8000/payment/verify/",  
        "website_url": "http://127.0.0.1:8000/",
        "amount": order.amount,
        "purchase_order_id": str(order.id),  # order's unique ID
        "purchase_order_name": order.product_name,
    }

    headers = {
        "Authorization": f"Key {settings.KHALTI_SECRET_KEY}",
        "Content-Type": "application/json",
    }

    response = requests.post(
        settings.KHALTI_INITIATE_URL,
        json=payload,
        headers=headers
    )

    if response.status_code == 200:
        data = response.json()
        payment_url = data.get("payment_url")
        return redirect(payment_url)
    else:
        return render(request, "khalti/failed.html", {"error": response.json()})


def verify_payment(request):
    pidx = request.GET.get("pidx") 
    order_id = request.GET.get("purchase_order_id")
    status = request.GET.get("status")

    if status != "Completed":
        return redirect("payment_failed")

    headers = {
        "Authorization": f"Key {settings.KHALTI_SECRET_KEY}",
        "Content-Type": "application/json",
    }

    response = requests.post(
        settings.KHALTI_VERIFY_URL,
        json={"pidx": pidx},
        headers=headers
    )

    if response.status_code == 200:
        data = response.json()

        if data.get("status") == "Completed":
            order = Order.objects.get(id=order_id)
            order.status = "completed"
            order.khalti_transaction_id = pidx
            order.save()

            return redirect("payment_success")
        else:
            return redirect("payment_failed")
    else:
        return redirect("payment_failed")
    

def checkout(request):
    return render(request, "khalti/initiate.html")


def payment_success(request):
    return render(request, "khalti/success.html")

def payment_failed(request):
    return render(request, "khalti/failed.html")