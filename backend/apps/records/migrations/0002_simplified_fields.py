from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('records', '0001_initial')]
    operations = [
        # Add new simple fields
        migrations.AddField(model_name='extractedrecord', name='name',
            field=models.CharField(max_length=300, blank=True, default='')),
        migrations.AddField(model_name='extractedrecord', name='gender',
            field=models.CharField(max_length=20, blank=True, default='')),
    ]
