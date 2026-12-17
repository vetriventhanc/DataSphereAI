from frontend.services.api_client import api_client


def get_backend_health():

    return api_client.get("/api/v1/health")


def get_backend_readiness():

    return api_client.get("/api/v1/health/ready")