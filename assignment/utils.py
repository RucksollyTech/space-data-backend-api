import requests
from django.conf import settings


def call_graphql_converter(query, variables):
    response = requests.post(
        settings.GRAPHQL_CONVERTER_URL,
        json={
            "query": query,
            "variables": variables
        },
        headers={"Content-Type": "application/json"},
        timeout=10
    )

    response.raise_for_status()
    data = response.json()

    if "errors" in data:
        raise ValueError(data["errors"])

    return data["data"]
