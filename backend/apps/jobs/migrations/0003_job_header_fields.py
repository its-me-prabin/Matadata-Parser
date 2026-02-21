from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('jobs', '0002_job_batch_fields')]
    operations = [
        migrations.AddField(model_name='job', name='header_district',
            field=models.CharField(max_length=200, blank=True, default='')),
        migrations.AddField(model_name='job', name='header_municipality',
            field=models.CharField(max_length=200, blank=True, default='')),
        migrations.AddField(model_name='job', name='header_ward_no',
            field=models.CharField(max_length=50, blank=True, default='')),
        migrations.AddField(model_name='job', name='header_polling_center',
            field=models.CharField(max_length=300, blank=True, default='')),
        migrations.AddField(model_name='job', name='header_province',
            field=models.CharField(max_length=200, blank=True, default='')),
        migrations.AddField(model_name='job', name='header_constituency',
            field=models.CharField(max_length=200, blank=True, default='')),
        migrations.AddField(model_name='job', name='header_raw',
            field=models.TextField(blank=True, default='')),
    ]
