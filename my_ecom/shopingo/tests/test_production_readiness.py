from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import PasswordResetCode
from shopingo.checkout_utils import process_demo_payment
from shopingo.models import (
    Category,
    Coupon,
    Order,
    OrderItem,
    Product,
    ShippingAddress,
)
from shopingo.services import StockError, finalize_order

User = get_user_model()


class ShopingoProductionReadinessTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="buyer",
            email="buyer@example.com",
            password="StrongPassword123!",
        )
        self.seller = User.objects.create_user(
            username="seller",
            email="seller@example.com",
            password="StrongPassword123!",
        )
        self.category = Category.objects.create(name="Electronics")
        self.product = Product.objects.create(
            title="Wireless Mouse",
            price=Decimal("100.00"),
            stock=5,
            category=self.category,
            seller=self.seller,
        )

    def test_robots_and_sitemap_return_200(self):
        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertIn(b"Sitemap:", robots.content)

        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertIn(self.product.slug.encode(), sitemap.content)

    def test_product_comparison_and_contact_pages(self):
        comp = self.client.get(reverse("product-comparison"))
        self.assertEqual(comp.status_code, 200)

        contact_get = self.client.get(reverse("contact"))
        self.assertEqual(contact_get.status_code, 200)

        contact_post = self.client.post(
            reverse("contact"),
            {"name": "Test", "email": "t@example.com", "message": "Hello"},
            follow=True,
        )
        self.assertEqual(contact_post.status_code, 200)

    def test_coupon_max_uses_and_finalize_order_deducts_stock(self):
        coupon = Coupon.objects.create(
            code="SAVE10",
            discount_percent=10,
            active=True,
            max_uses=1,
        )
        self.assertTrue(coupon.is_valid())

        address = ShippingAddress.objects.create(
            user=self.user,
            first_name="Test",
            last_name="Buyer",
            email="buyer@example.com",
            phone="01712345678",
            address1="123 Main St",
            country="Bangladesh",
        )
        order = Order.objects.create(
            user=self.user,
            shipping_address=address,
            subtotal=Decimal("200.00"),
            shipping_charge=Decimal("0.00"),
            discount=Decimal("20.00"),
            total_amount=Decimal("180.00"),
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            user=self.user,
            quantity=2,
            price=Decimal("100.00"),
            item_total=Decimal("200.00"),
        )

        completed, invoice, _payment = finalize_order(order, coupon_code="SAVE10")
        self.product.refresh_from_db()
        coupon.refresh_from_db()

        self.assertEqual(self.product.stock, 3)
        self.assertEqual(coupon.used_count, 1)
        self.assertFalse(coupon.is_valid())
        self.assertIsNotNone(invoice)

        # Public order tracking masks phone number
        tracking_resp = self.client.get(
            reverse("order-tracking"), {"tracking_id": completed.tracking_id}
        )
        self.assertEqual(tracking_resp.status_code, 200)
        self.assertNotContains(tracking_resp, "01712345678")
        self.assertContains(tracking_resp, "5678")

    def test_finalize_order_raises_on_insufficient_stock(self):
        order = Order.objects.create(
            user=self.user,
            subtotal=Decimal("1000.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("1000.00"),
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            user=self.user,
            quantity=10,
            price=Decimal("100.00"),
            item_total=Decimal("1000.00"),
        )
        with self.assertRaises(StockError):
            finalize_order(order)

    def test_forgot_password_no_enumeration_and_rate_limit(self):
        resp = self.client.post(
            reverse("forgot-password"), {"email": "nobody@example.com"}, follow=True
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(
            resp, "If an account with that email exists, a reset code has been sent."
        )

        self.client.post(reverse("forgot-password"), {"email": self.user.email})
        self.assertTrue(PasswordResetCode.objects.filter(email=self.user.email).exists())

        for _ in range(5):
            r = self.client.post(reverse("verify_code"), {"code": "000000"})
        r = self.client.post(reverse("verify_code"), {"code": "000000"})
        self.assertRedirects(r, reverse("forgot-password"))

    def test_product_price_edit_updates_selling_price(self):
        self.assertEqual(self.product.orginal_price, Decimal("100.00"))
        self.assertEqual(self.product.discount_price, Decimal("0"))

        self.product.price = Decimal("150.00")
        self.product.save()
        self.product.refresh_from_db()

        self.assertEqual(self.product.orginal_price, Decimal("150.00"))
        self.assertEqual(self.product.discount_price, Decimal("0"))

    def test_legal_and_faq_pages_return_200(self):
        for name in ("privacy-policy", "terms-conditions", "refund-policy", "faq"):
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200, msg=f"{name} failed")

    @override_settings(ALLOW_DEMO_PAYMENTS=False)
    def test_demo_online_payments_blocked_in_production(self):
        order = Order.objects.create(
            user=self.user,
            subtotal=Decimal("100.00"),
            shipping_charge=Decimal("0.00"),
            total_amount=Decimal("100.00"),
        )
        payment, errors = process_demo_payment(order, "CARD", {})
        self.assertIsNone(payment)
        self.assertTrue(errors)

        cod_payment, cod_errors = process_demo_payment(order, "COD", {})
        self.assertIsNotNone(cod_payment)
        self.assertEqual(cod_errors, [])
