from getpass import getpass
import os
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from school.models import User, Profile

class Command(BaseCommand):
    @transaction.atomic
    def handle(self, *args, **options):
        username = "admin@@##"
        if User.objects.filter(username=username).exists():
            raise CommandError("The host account already exists.")
        password = os.environ.get("SCHOOL_INITIAL_PASSWORD") or getpass("Initial host password: ")
        if len(password) < 8:
            raise CommandError("Use at least 8 characters.")
        user = User.objects.create_user(username=username,password=password,first_name="مدیر مدرسه")
        Profile.objects.create(user=user,role="host")
        self.stdout.write("Host account created.")
