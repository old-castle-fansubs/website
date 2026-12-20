from django.db import migrations

# Dash writes her name with a capital letter; news bylines follow.


def forwards(apps, schema_editor):
    News = apps.get_model("oc_website", "News")
    News.objects.filter(author="dash").update(author="Dash")


class Migration(migrations.Migration):
    dependencies = [("oc_website", "0039_longer_synopses")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
