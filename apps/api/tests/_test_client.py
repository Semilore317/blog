from typing import Protocol, cast

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient


class ResponseClient(Protocol):
    def get(self, url: str) -> httpx.Response: ...

    def post(
        self,
        url: str,
        *,
        json: object | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response: ...


def create_test_client(app: FastAPI) -> ResponseClient:
    return cast(ResponseClient, TestClient(app))
