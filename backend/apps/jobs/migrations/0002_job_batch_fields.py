from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('jobs', '0001_initial')]
    operations = [
        migrations.AddField(model_name='job', name='batch_page_from',
            field=models.IntegerField(default=1, help_text='First page of current batch (1-based)')),
        migrations.AddField(model_name='job', name='batch_page_to',
            field=models.IntegerField(null=True, blank=True, help_text='Last page of current batch (null=all)')),
        migrations.AddField(model_name='job', name='last_page_done',
            field=models.IntegerField(default=0, help_text='Last page fully completed')),
    ]
