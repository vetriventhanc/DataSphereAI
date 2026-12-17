import httpx

from backend.app.core.config import settings


API_BASE_URL = (
    f"http://{settings.API_HOST}:{settings.API_PORT}"
)


class APIClient:

    def __init__(self):
        self.base_url = API_BASE_URL
        self.timeout = 30.0

    def get(self, endpoint: str):

        try:
            response = httpx.get(
                f"{self.base_url}{endpoint}",
                timeout=self.timeout
            )

            response.raise_for_status()

            return response.json()

        except httpx.HTTPError as error:

            return {
                "success": False,
                "error": str(error)
            }

    def post(self, endpoint: str, data: dict):

        try:
            response = httpx.post(
                f"{self.base_url}{endpoint}",
                json=data,
                timeout=self.timeout
            )

            response.raise_for_status()

            return response.json()

        except httpx.HTTPError as error:

            return {
                "success": False,
                "error": str(error)
            }

    def upload(self, endpoint: str, uploaded_file):

        try:
            response = httpx.post(
                f"{self.base_url}{endpoint}",
                files={
                    "file": (
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        uploaded_file.type or "application/octet-stream"
                    )
                },
                timeout=60.0
            )

            response.raise_for_status()

            return response.json()

        except httpx.HTTPError as error:

            return {
                "success": False,
                "error": str(error)
            }


api_client = APIClient()