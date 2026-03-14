import os
import sys
from django.conf import settings
from django.core.management import execute_from_command_line
from django.urls import path
from django.http import JsonResponse, HttpResponse
from django.db import models, connection


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY='lab-secret-key',
        ROOT_URLCONF=__name__,
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': os.path.join(BASE_DIR, 'db.sqlite3'),
            }
        },
        INSTALLED_APPS=['__main__'],
        TEMPLATES=[{
            'BACKEND': 'django.template.backends.django.DjangoTemplates',
            'DIRS': [BASE_DIR],
        }],
    )

import django

django.setup()


class Client(models.Model):
    name = models.CharField(max_length=255, unique=True)
    total_purchases = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    current_balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    credit_limit = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    current_debt = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    comment = models.TextField(blank=True)

    class Meta:
        app_label = '__main__'
        db_table = 'clients_table'  # чтобы избежать проблем с __main__

    @property
    def remaining_credit(self):
        return self.credit_limit - self.current_debt


from django.shortcuts import render


def index_view(request):
    return render(request, 'index.html')


def static_css(request):
    try:
        with open(os.path.join(BASE_DIR, 'styles.css'), 'r', encoding='utf-8') as f:
            return HttpResponse(f.read(), content_type="text/css")
    except FileNotFoundError:
        return HttpResponse("/* styles.css not found */", content_type="text/css")


def api_search_client(request):
    query = request.GET.get('q', '').strip()
    if query:
        clients = Client.objects.filter(name__icontains=query)
        if clients.exists():
            c = clients.first()
            return JsonResponse({
                'found': True,
                'name': c.name,
                'total_purchases': str(c.total_purchases),
                'current_balance': str(c.current_balance),
                'credit_limit': str(c.credit_limit),
                'current_debt': str(c.current_debt),
                'remaining_credit': str(c.remaining_credit),
                'comment': c.comment
            })
    return JsonResponse({'found': False})


urlpatterns = [
    path('', index_view),
    path('static/styles.css', static_css),
    path('api/search/', api_search_client),
]


def setup_database():
    print("Проверка структуры базы данных...")

    # Прямое создание таблицы, если её нет
    with connection.schema_editor() as schema_editor:
        if Client._meta.db_table not in connection.introspection.table_names():
            print(f"Создание таблицы {Client._meta.db_table}...")
            schema_editor.create_model(Client)

    # Наполнение данными
    if not Client.objects.exists():
        Client.objects.create(
            name="Иванов Иван Иванович",
            total_purchases=150000.00,
            current_balance=5000.00,
            credit_limit=50000.00,
            current_debt=10000.00,
            comment="Надежный клиент."
        )
        Client.objects.create(
            name="Петров Петр Сергеевич",
            total_purchases=20000.00,
            current_balance=0.00,
            credit_limit=10000.00,
            current_debt=9500.00,
            comment="ВНИМАНИЕ: Просрочка!"
        )
        print("Тестовые данные добавлены.")


if __name__ == '__main__':
    if 'runserver' in sys.argv:
        setup_database()
    execute_from_command_line(sys.argv)