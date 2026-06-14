import requests
import pandas as pd
from io import BytesIO
import time

DATASET_ID = "23b6e66c-6122-4b7b-be70-7862b7eeaa0b"


def safe_request(url, timeout=60, retries=5):
    last_error = None

    for i in range(retries):
        try:
            print(f"🌐 attempt {i+1}: {url}")

            response = requests.get(url, timeout=timeout)

            # 🔥 важливо: перевірка тут, всередині retry
            response.raise_for_status()

            return response

        except (requests.exceptions.Timeout,
                requests.exceptions.ConnectionError,
                requests.exceptions.HTTPError) as e:

            print(f"❌ failed attempt {i+1}: {e}")
            last_error = e
            time.sleep(3)

    raise Exception(f"API недоступний після retry: {last_error}")


def get_resources():
    url = f"https://data.gov.ua/api/3/action/package_show?id={DATASET_ID}"
    response = safe_request(url, timeout=60)
    return response.json()["result"]["resources"]


def get_first_resource():
    resources = get_resources()

    if not resources:
        raise Exception("Ресурси не знайдено")

    return resources[0]


def load_raw_data():
    resource = get_first_resource()

    response = safe_request(
        resource["url"],
        timeout=120
    )

    df = pd.read_excel(
        BytesIO(response.content),
        sheet_name="Данi.ua"
    )

    meta = {
        "resource_name": resource.get("name"),
        "resource_url": resource.get("url"),
        "resource_format": resource.get("format"),
        "dataset_id": DATASET_ID
    }

    return df, meta