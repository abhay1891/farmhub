import json
import re
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from store.models import Product, Category
from payment.models import Order, OrderItem
from django.contrib.auth.models import User
from django.db.models import Q, Avg, Min, Max, Count


def get_greeting_response():
    return (
        "👋 Hello! Welcome to **Farm Hub**! I'm your shopping assistant.\n\n"
        "Here's what I can help you with:\n"
        "• 🛒 **Product info** — Ask about any product or category\n"
        "• 💰 **Prices** — Get prices for specific items\n"
        "• 📦 **Orders** — Check your order status (login required)\n"
        "• 🏷️ **Categories** — Browse available categories\n"
        "• 🔍 **Search** — Find products by name\n\n"
        "Just type your question below!"
    )


def get_all_categories():
    categories = Category.objects.all()
    if not categories:
        return "We don't have any categories set up yet. Please check back later!"
    
    cat_list = ", ".join([f"**{c.name}**" for c in categories])
    return f"🏷️ We have the following categories:\n{cat_list}\n\nWould you like to see products in a specific category?"


def get_products_by_category(category_name):
    try:
        category = Category.objects.get(name__iexact=category_name)
        products = Product.objects.filter(category=category)
        if not products:
            return f"No products found in the **{category.name}** category right now."
        
        response = f"🌿 Products in **{category.name}**:\n\n"
        for p in products:
            response += f"• **{p.name}** — ₹{p.price}\n"
        return response
    except Category.DoesNotExist:
        return f"Sorry, we don't have a category called '{category_name}'. Type **categories** to see available ones."


def search_products(query):
    products = Product.objects.filter(
        Q(name__icontains=query) | Q(description__icontains=query)
    )
    if not products:
        return f"🔍 No products found matching '**{query}**'. Try a different search term or type **products** to see all."
    
    response = f"🔍 Search results for '**{query}**':\n\n"
    for p in products:
        desc = p.description[:60] + "..." if p.description and len(p.description) > 60 else (p.description or "No description")
        response += f"• **{p.name}** — ₹{p.price}  \n  _{desc}_\n"
    return response


def get_product_price(product_name):
    products = Product.objects.filter(name__icontains=product_name)
    if not products:
        return f"Sorry, I couldn't find a product called '**{product_name}**'."
    
    if products.count() == 1:
        p = products.first()
        return f"💰 **{p.name}** is priced at **₹{p.price}**."
    
    response = f"💰 Here are the prices for products matching '**{product_name}**':\n\n"
    for p in products:
        response += f"• **{p.name}** — ₹{p.price}\n"
    return response


def get_all_products():
    products = Product.objects.all()
    if not products:
        return "We don't have any products listed yet. Check back soon!"
    
    response = f"🛒 We have **{products.count()}** products available:\n\n"
    for p in products[:15]:  # Limit to 15 products
        response += f"• **{p.name}** — ₹{p.price}\n"
    if products.count() > 15:
        response += f"\n_...and {products.count() - 15} more. Search for a specific product to find it!_"
    return response


def get_product_details(product_name):
    products = Product.objects.filter(name__icontains=product_name)
    if not products:
        return f"Sorry, I couldn't find '**{product_name}**'. Try searching with a different name."
    
    p = products.first()
    response = f"📋 **{p.name}**\n\n"
    response += f"• **Price:** ₹{p.price}\n"
    response += f"• **Category:** {p.category.name}\n"
    if p.description:
        response += f"• **Description:** {p.description}\n"
    return response


def get_user_orders(user):
    if not user.is_authenticated:
        return "🔒 You need to be **logged in** to view your orders. Please log in first!"
    
    orders = Order.objects.filter(user=user).order_by('-date_ordered')
    if not orders:
        return "📦 You haven't placed any orders yet. Start shopping and come back!"
    
    response = f"📦 Your recent orders:\n\n"
    for order in orders[:5]:
        status = "✅ Shipped" if order.shipped else "⏳ Processing"
        items = OrderItem.objects.filter(order=order)
        item_names = ", ".join([item.product.name for item in items])
        response += f"• **Order #{order.id}** — ₹{order.amount_paid}  \n"
        response += f"  Status: {status} | Date: {order.date_ordered.strftime('%d %b %Y')}\n"
        if item_names:
            response += f"  Items: _{item_names}_\n"
        response += "\n"
    
    if orders.count() > 5:
        response += f"_Showing latest 5 of {orders.count()} orders._"
    return response


def get_order_status(user, order_id):
    if not user.is_authenticated:
        return "🔒 You need to be **logged in** to check order status."
    
    try:
        order = Order.objects.get(id=order_id, user=user)
        items = OrderItem.objects.filter(order=order)
        
        response = f"📦 **Order #{order.id}**\n\n"
        response += f"• **Status:** {'✅ Shipped' if order.shipped else '⏳ Processing'}\n"
        response += f"• **Total:** ₹{order.amount_paid}\n"
        response += f"• **Ordered:** {order.date_ordered.strftime('%d %b %Y, %I:%M %p')}\n"
        if order.shipped and order.date_shipped:
            response += f"• **Shipped:** {order.date_shipped.strftime('%d %b %Y, %I:%M %p')}\n"
        response += f"\n**Items ordered:**\n"
        for item in items:
            response += f"  • {item.product.name} × {item.quantity} — ₹{item.price}\n"
        return response
    except Order.DoesNotExist:
        return f"Sorry, I couldn't find an order with ID **#{order_id}** for your account."


def get_price_range():
    stats = Product.objects.aggregate(
        min_price=Min('price'),
        max_price=Max('price'),
        avg_price=Avg('price'),
        total=Count('id')
    )
    if not stats['total']:
        return "No products available yet."
    
    return (
        f"💰 **Price Overview:**\n\n"
        f"• **Cheapest:** ₹{stats['min_price']}\n"
        f"• **Most Expensive:** ₹{stats['max_price']}\n"
        f"• **Average Price:** ₹{stats['avg_price']:.2f}\n"
        f"• **Total Products:** {stats['total']}"
    )


def get_help_response():
    return (
        "🤖 **Farm Hub Chatbot — Help**\n\n"
        "Here are some things you can ask me:\n\n"
        "**Products & Prices:**\n"
        "• \"Show all products\"\n"
        "• \"What categories do you have?\"\n"
        "• \"Show me vegetables\" or \"Show me fruits\"\n"
        "• \"Price of tomato\"\n"
        "• \"Tell me about potatoes\"\n"
        "• \"What's the price range?\"\n\n"
        "**Orders:**\n"
        "• \"Show my orders\"\n"
        "• \"Status of order 5\"\n\n"
        "**General:**\n"
        "• \"What payment methods do you accept?\"\n"
        "• \"How do I place an order?\"\n"
        "• \"Contact information\"\n"
    )


def get_payment_info():
    return (
        "💳 **Payment Information:**\n\n"
        "We accept payments through **Razorpay**, which supports:\n"
        "• 💳 Credit / Debit Cards\n"
        "• 🏦 Net Banking\n"
        "• 📱 UPI (Google Pay, PhonePe, etc.)\n"
        "• 📲 Mobile Wallets\n\n"
        "All transactions are **secure and encrypted**."
    )


def get_ordering_help():
    return (
        "🛍️ **How to Place an Order:**\n\n"
        "1. Browse products on the **Home** page or by **Category**\n"
        "2. Click on a product to view details\n"
        "3. Click **Add to Cart** and select quantity\n"
        "4. Go to your **Cart** (top-right corner)\n"
        "5. Click **Checkout** and fill in your shipping details\n"
        "6. Complete payment via **Razorpay**\n"
        "7. You'll get a confirmation once the order is placed! ✅\n\n"
        "Need an account? Click **Register** to sign up!"
    )


def get_contact_info():
    return (
        "📞 **Contact Us:**\n\n"
        "• 📧 Email: support@farmhub.com\n"
        "• 📱 Phone: +91 1234567890\n"
        "• 🕐 Hours: Mon-Sat, 9 AM — 6 PM\n\n"
        "Or simply ask me your questions right here!"
    )


def process_message(message, user):
    """Process user message and return appropriate response."""
    msg = message.lower().strip()
    
    # Greetings
    if msg in ['hi', 'hello', 'hey', 'hii', 'hola', 'namaste', 'start']:
        return get_greeting_response()
    
    # Help
    if msg in ['help', 'what can you do', 'commands', 'menu'] or 'help' in msg:
        return get_help_response()
    
    # Categories
    if msg in ['categories', 'category', 'all categories'] or 'categories' in msg or 'category list' in msg:
        return get_all_categories()
    
    # All products
    if msg in ['products', 'all products', 'show products', 'show all products', 'list products']:
        return get_all_products()
    
    # Payment info
    if any(kw in msg for kw in ['payment', 'pay', 'payment method', 'how to pay', 'razorpay', 'upi']):
        return get_payment_info()
    
    # Ordering help
    if any(kw in msg for kw in ['how to order', 'how to buy', 'place order', 'how do i order', 'how to place']):
        return get_ordering_help()
    
    # Contact info
    if any(kw in msg for kw in ['contact', 'email', 'phone', 'support', 'reach']):
        return get_contact_info()
    
    # Price range / overview
    if any(kw in msg for kw in ['price range', 'price overview', 'cheapest', 'expensive', 'budget']):
        return get_price_range()
    
    # Order status by ID (e.g., "order 5", "status of order 5", "order #5")
    order_match = re.search(r'order\s*#?\s*(\d+)', msg)
    if order_match:
        order_id = int(order_match.group(1))
        return get_order_status(user, order_id)
    
    # My orders
    if any(kw in msg for kw in ['my order', 'my orders', 'show orders', 'order history', 'past orders', 'track order']):
        return get_user_orders(user)
    
    # Category-specific products
    categories = Category.objects.all()
    for cat in categories:
        if cat.name.lower() in msg:
            return get_products_by_category(cat.name)
    
    # Price query
    price_match = re.search(r'(?:price|cost|how much|rate)\s+(?:of|for|is)?\s*(.+)', msg)
    if price_match:
        product_name = price_match.group(1).strip().strip('?')
        return get_product_price(product_name)
    
    # Product details query
    detail_match = re.search(r'(?:tell me about|details|info|about|describe)\s+(.+)', msg)
    if detail_match:
        product_name = detail_match.group(1).strip().strip('?')
        return get_product_details(product_name)
    
    # Search for product
    search_match = re.search(r'(?:search|find|look for|show me)\s+(.+)', msg)
    if search_match:
        query = search_match.group(1).strip().strip('?')
        return search_products(query)
    
    # Thank you
    if any(kw in msg for kw in ['thank', 'thanks', 'bye', 'goodbye']):
        return "You're welcome! 😊 Feel free to ask anytime. Happy shopping at **Farm Hub**! 🌿"
    
    # Fallback — try searching products
    products = Product.objects.filter(
        Q(name__icontains=msg) | Q(description__icontains=msg)
    )
    if products.exists():
        return search_products(msg)
    
    return (
        f"🤔 I'm not sure I understand '**{message}**'.\n\n"
        "Try asking about:\n"
        "• **products** or **categories**\n"
        "• **price of [product name]**\n"
        "• **my orders**\n"
        "• **how to order**\n\n"
        "Type **help** for all available commands!"
    )


@csrf_exempt
def chatbot_response(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('message', '').strip()
            
            if not user_message:
                return JsonResponse({'response': 'Please type a message!'})
            
            response = process_message(user_message, request.user)
            return JsonResponse({'response': response})
        except json.JSONDecodeError:
            return JsonResponse({'response': 'Sorry, something went wrong. Please try again.'}, status=400)
    
    return JsonResponse({'error': 'Only POST requests are allowed.'}, status=405)
