from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group


class Command(BaseCommand):
    help = 'Create default permission groups for the application'

    def handle(self, *args, **kwargs):
        groups = ['operator', 'reviewer', 'admin_staff']
        for name in groups:
            group, created = Group.objects.get_or_create(name=name)
            if created:
                self.stdout.write(self.style.SUCCESS(f'  Created group: {name}'))
            else:
                self.stdout.write(f'  Group already exists: {name}')
        self.stdout.write(self.style.SUCCESS('Groups initialised.'))
