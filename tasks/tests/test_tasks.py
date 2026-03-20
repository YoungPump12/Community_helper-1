from django.contrib.auth.models import User
from rest_framework.test import APIClient
from django.urls import reverse


def test_create_task():
    client = APIClient()

    user = User.objects.create_user(
        username="tester",
        password="123456"
    )

    client.force_authenticate(user=user)

    response = client.post("/api/tasks/", {
        "title": "Test task",
        "description": "Testing API"
    })

    assert response.status_code == 201