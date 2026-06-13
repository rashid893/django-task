import pandas as pd

from django.core.management.base import BaseCommand
from routing.models import FuelStation


class Command(BaseCommand):
    help = "Import fuel stations from CSV"

    def add_arguments(self, parser):
        parser.add_argument("csv_path", type=str)

    def handle(self, *args, **options):

        csv_path = options["csv_path"]

        df = pd.read_csv(csv_path)

        FuelStation.objects.all().delete()

        for _, row in df.iterrows():

            FuelStation.objects.create(
                opis_id=row["OPIS Truckstop ID"],
                name=row["Truckstop Name"],
                address=row["Address"],
                city=row["City"],
                state=row["State"],
                retail_price=row["Retail Price"]
            )

        self.stdout.write(
            self.style.SUCCESS("Fuel stations imported successfully")
        )