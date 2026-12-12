# MissionRadar Free  --  Shared HTTP Client
# Centralise la configuration httpx (retry, timeout, user-agent, etc.)

import httpx
from contextlib import contextmanager
from typing import Optional, Dict, Any


DEFAULT_HEADERS = {
    "User-Agent": "MissionRadar/1.0 (+https://github.com/bouhaddioui-hash/-mission-radar-free)",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}


@contextmanager
def get_http_client(
    timeout: float = 30.0,
    headers: Optional[Dict[str, str]] = None,
    follow_redirects: bool = True,
    max_retries: int = 3,
):
    """
    Cree un client HTTP configure avec retry et headers par defaut.

    Usage:
        with get_http_client(timeout=30.0, headers={"Authorization": "Bearer xxx"}) as client:
            resp = client.get("https://api.example.com/...")
            resp.raise_for_status()
            data = resp.json()
    """
    merged_headers = {**DEFAULT_HEADERS}
    if headers:
        merged_headers.update(headers)

    # Transport avec retry
    transport = httpx.HTTPTransport(retries=max_retries)

    client = httpx.Client(
        timeout=httpx.Timeout(timeout),
        headers=merged_headers,
        follow_redirects=follow_redirects,
        transport=transport,
    )

    try:
        yield client
    finally:
        client.close()


def quick_get(url: str, params: Optional[Dict] = None, headers: Optional[Dict] = None, timeout: float = 30.0) -> httpx.Response:
    """Helper pour un GET simple sans context manager"""
    with get_http_client(timeout=timeout, headers=headers) as client:
        return client.get(url, params=params)


def quick_post(url: str, json: Optional[Dict] = None, headers: Optional[Dict] = None, timeout: float = 30.0) -> httpx.Response:
    """Helper pour un POST simple sans context manager"""
    with get_http_client(timeout=timeout, headers=headers) as client:
        return client.post(url, json=json)


if __name__ == "__main__":
    # Test rapide
    with get_http_client() as client:
        r = client.get("https://httpbin.org/get")
        print(f"Status: {r.status_code}")
        print(f"Headers: {dict(r.headers)}")