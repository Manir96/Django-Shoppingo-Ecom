from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from django.urls import path, include, re_path
from django.conf import settings
from django.views.static import serve

from shopingo import error_views
from shopingo.sitemaps import CategorySitemap, ProductSitemap, StaticViewSitemap

sitemaps = {
    'static': StaticViewSitemap,
    'categories': CategorySitemap,
    'products': ProductSitemap,
}


def robots_txt(request):
    sitemap_url = request.build_absolute_uri('/sitemap.xml')
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /account-",
        "Disallow: /checkout-",
        "Disallow: /oauth/",
        "Disallow: /chaining/",
        f"Sitemap: {sitemap_url}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


urlpatterns = [
    path('admin/', admin.site.urls),
    path('robots.txt', robots_txt, name='robots-txt'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    path('search/', error_views.product_search, name='product-search'),
    path('', include('shopingo.urls')),
    path('', include('accounts.urls')),
    path('oauth/', include('social_django.urls', namespace='social')),
    path('chaining/', include('smart_selects.urls')),
    path('ckeditor5/', include('django_ckeditor_5.urls')),
]

# Media serving for local / small deploys when SERVE_MEDIA=True (WhiteNoise does not serve media)
if settings.DEBUG or getattr(settings, 'SERVE_MEDIA', False):
    urlpatterns += [
        re_path(
            r'^media/(?P<path>.*)$',
            serve,
            {'document_root': settings.MEDIA_ROOT},
        ),
    ]

# Custom error handlers (used when DEBUG=False; also available via /errors/<code>/)
handler400 = 'shopingo.error_views.bad_request'
handler403 = 'shopingo.error_views.permission_denied'
handler404 = 'shopingo.error_views.page_not_found'
handler500 = 'shopingo.error_views.server_error'
