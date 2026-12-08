"""Angel One SmartAPI adapter.

This module only reads market data. It deliberately exposes no order-placement
methods because the project is a decision-support system, not an execution bot.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

import pyotp
from SmartApi import SmartConnect

from backend.config import get_settings


class AngelOneConfigurationError(RuntimeError):
    """Raised when required SmartAPI credentials are missing."""


class AngelOneClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client: SmartConnect | None = None
        self.session_data: dict[str, Any] | None = None

    def connect(self) -> dict[str, Any]:
        required = {
            "ANGEL_API_KEY": self.settings.angel_api_key,
            "ANGEL_CLIENT_CODE": self.settings.angel_client_code,
            "ANGEL_PIN": self.settings.angel_pin,
            "ANGEL_TOTP_SECRET": self.settings.angel_totp_secret,
        }
        missing = [name for name, value in required.items() if not value]
        if missing:
            raise AngelOneConfigurationError(
                "Missing Angel One environment settings: " + ", ".join(missing)
            )

        api = SmartConnect(api_key=self.settings.angel_api_key)
        totp = pyotp.TOTP(self.settings.angel_totp_secret).now()
        response = api.generateSession(
            self.settings.angel_client_code,
            self.settings.angel_pin,
            totp,
        )
        if not response or response.get("status") is not True:
            message = (response or {}).get("message", "Unknown SmartAPI login error")
            raise RuntimeError(f"Angel One authentication failed: {message}")

        self.client = api
        self.session_data = response.get("data", {})
        return {"authenticated": True, "message": "Angel One session created"}

    def _get_client(self) -> SmartConnect:
        if self.client is None:
            self.connect()
        assert self.client is not None
        return self.client

    def get_nifty50_ltp(self) -> dict[str, Any]:
        client = self._get_client()
        result = client.ltpData(
            self.settings.angel_exchange,
            self.settings.nifty50_trading_symbol,
            self.settings.nifty50_symbol_token,
        )
        if not result or result.get("status") is not True:
            raise RuntimeError((result or {}).get("message", "Unable to fetch NIFTY 50 LTP"))
        return result.get("data", {})

    def get_historical_candles(
        self,
        interval: str,
        from_date: datetime,
        to_date: datetime,
    ) -> list[list[Any]]:
        client = self._get_client()
        params = {
            "exchange": self.settings.angel_exchange,
            "symboltoken": self.settings.nifty50_symbol_token,
            "interval": interval,
            "fromdate": from_date.strftime("%Y-%m-%d %H:%M"),
            "todate": to_date.strftime("%Y-%m-%d %H:%M"),
        }
        result = client.getCandleData(params)
        if not result or result.get("status") is not True:
            raise RuntimeError((result or {}).get("message", "Unable to fetch historical candles"))
        return result.get("data") or []
