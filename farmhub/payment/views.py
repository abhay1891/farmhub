from django.shortcuts import render, redirect
from cart.cart import Cart
from payment.forms import ShippingForm, PaymentForm
from payment.models import ShippingAddress, Order, OrderItem
from django.contrib.auth.models import User
from django.contrib import messages
from store.models import Product, Profile
import datetime
import razorpay  # Import Razorpay SDK
from django.views.decorators.csrf import csrf_exempt  # Import csrf_exempt
from django.shortcuts import render

# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=("rzp_test_F3W2GSYuIIE", "ZmcFXVayEAN19L0WF2KayhGN"))

def orders(request, pk):
    if request.user.is_authenticated and request.user.is_superuser:
        # Get the order
        order = Order.objects.get(id=pk)
        # Get the order items
        items = OrderItem.objects.filter(order=pk)

        if request.POST:
            status = request.POST['shipping_status']
            # Check if true or false
            order.update(shipped=(status == "true"), date_shipped=datetime.datetime.now() if status == "true" else None)
            messages.success(request, "Shipping Status Updated")
            return redirect('home')

        return render(request, 'payment/orders.html', {"order": order, "items": items})
    else:
        messages.success(request, "Access Denied")
        return redirect('home')

def not_shipped_dash(request):
    if request.user.is_authenticated and request.user.is_superuser:
        orders = Order.objects.filter(shipped=False)
        if request.POST:
            num = request.POST['num']
            order = Order.objects.filter(id=num)
            order.update(shipped=True, date_shipped=datetime.datetime.now())
            messages.success(request, "Shipping Status Updated")
            return redirect('home')

        return render(request, "payment/not_shipped_dash.html", {"orders": orders})
    else:
        messages.success(request, "Access Denied")
        return redirect('home')

def shipped_dash(request):
    if request.user.is_authenticated and request.user.is_superuser:
        orders = Order.objects.filter(shipped=True)
        if request.POST:
            num = request.POST['num']
            order = Order.objects.filter(id=num)
            order.update(shipped=False)
            messages.success(request, "Shipping Status Updated")
            return redirect('home')

        return render(request, "payment/shipped_dash.html", {"orders": orders})
    else:
        messages.success(request, "Access Denied")
        return redirect('home')

def process_order(request):
    if request.method == "POST":
        # Get the cart
        cart = Cart(request)
        cart_products = cart.get_prods()
        quantities = cart.get_quants()
        totals = cart.cart_total()

        # Get Billing Info from the last page
        payment_form = PaymentForm(request.POST or None)
        my_shipping = request.session.get('my_shipping')

        # Gather Order Info
        full_name = my_shipping['shipping_full_name']
        email = my_shipping['shipping_email']
        shipping_address = f"{my_shipping['shipping_address1']}\n{my_shipping['shipping_address2']}\n{my_shipping['shipping_city']}\n{my_shipping['shipping_state']}\n{my_shipping['shipping_zipcode']}\n{my_shipping['shipping_country']}"
        amount_paid = totals * 100  # Razorpay expects the amount in paise

        # Create an Order
        if request.user.is_authenticated:
            user = request.user
            create_order = Order(user=user, full_name=full_name, email=email, shipping_address=shipping_address, amount_paid=amount_paid)
            create_order.save()
            order_id = create_order.pk
        else:
            create_order = Order(full_name=full_name, email=email, shipping_address=shipping_address, amount_paid=amount_paid)
            create_order.save()
            order_id = create_order.pk

        # Add order items
        for product in cart_products:
            product_id = product.id
            price = product.price  # Always use the product price
            for key, value in quantities.items():
                if int(key) == product.id:
                    create_order_item = OrderItem(order_id=order_id, product_id=product_id, quantity=value, price=price)
                    create_order_item.save()

        # Delete our cart
        del request.session['session_key']

        # Delete shopping cart in database (old_cart field)
        current_user = Profile.objects.filter(user__id=request.user.id)
        current_user.update(old_cart="")

        # # Create Razorpay order
        razorpay_order = razorpay_client.order.create({
            'amount': amount_paid,  # Amount in paise
            'currency': 'INR',
            'payment_capture': 1,  # Auto capture the payment
        })

        # Pass the Razorpay order ID and amount to the template
        return render(request, "payment/billing_info.html", {
            "razorpay_order_id": razorpay_order['id'],
            "amount": amount_paid,
            "cart_products": cart_products,
            "quantities": quantities,
            "totals": totals,
            "shipping_info": my_shipping,
            "billing_form": payment_form
        })

    else:
        messages.success(request, "Access Denied")
        return redirect('home')

def billing_info(request):
    if request.POST:
        # Get the cart
        cart = Cart(request)
        cart_products = cart.get_prods()
        quantities = cart.get_quants()
        totals = cart.cart_total()

        # Create a session with Shipping Info
        my_shipping = request.POST
        request.session['my_shipping'] = my_shipping

        # Check to see if user is logged in
        billing_form = PaymentForm()
        return render(request, "payment/billing_info.html", {
            "cart_products": cart_products,
            "quantities": quantities,
            "totals": totals,
            "shipping_info": request.POST,
            "billing_form": billing_form
        })

    else:
        messages.success(request, "Access Denied")
        return redirect('home')

def checkout(request):
    # Get the cart
    cart = Cart(request)
    cart_products = cart.get_prods()
    quantities = cart.get_quants()
    totals = cart.cart_total()

    if request.user.is_authenticated:
        shipping_user = ShippingAddress.objects.get(user__id=request.user.id)
        shipping_form = ShippingForm(request.POST or None, instance=shipping_user)
        return render(request, "payment/checkout.html", {
            "cart_products": cart_products,
            "quantities": quantities,
            "totals": totals,
            "shipping_form": shipping_form
        })
    else:
        shipping_form = ShippingForm(request.POST or None)
        return render(request, "payment/checkout.html", {
            "cart_products": cart_products,
            "quantities": quantities,
            "totals": totals,
            "shipping_form": shipping_form
        })

def payment_success(request):
    messages.success(request, "Payment was successful!")
    return render(request, "payment/payment_success.html", {})

def payment_failed(request):
    messages.error(request, "Payment failed. Please try again.")
    return render(request, "payment/payment_failed.html", {})

@csrf_exempt
def process_order(request):
    if request.method == "POST":
        # Existing code...

        # Verify payment signature
        razorpay_payment_id = request.POST.get('razorpay_payment_id')
        razorpay_signature = request.POST.get('razorpay_signature')
        order_id = request.POST.get('razorpay_order_id')

        # Create a signature string
        generated_signature = f"{order_id}|{razorpay_payment_id}"
        if razorpay_client.utility.verify_payment_signature({
            'razorpay_order_id': order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        }):
            # Payment is successful
            return redirect('payment_success')
        else:
            # Payment failed
            return redirect('payment_failed')

    else:
        messages.success(request, "Access Denied")
        return redirect('home')
    
   
