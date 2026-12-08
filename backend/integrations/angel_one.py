"""Angel One SmartAPI read-only adapter for NIFTY 50."""
from __future__ import annotations
from datetime import datetime
from functools import lru_cache
from typing import Any
import pyotp
import requests
from SmartApi import SmartConnect
from backend.config import get_settings

SCRIP_MASTER_URL = "https://margincalculator.angelone.in/OpenAPI_File/files/OpenAPIScripMaster.json"


class AngelOneConfigurationError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _verified_nifty_token() -> str:
    """Resolve NIFTY 50's current token from Angel One's daily instrument master."""
    settings = get_settings()
    response = requests.get(SCRIP_MASTER_URL, timeout=20)
    response.raise_for_status()
    instruments = response.json()
    for item in instruments:
        if str(item.get("token")) == str(settings.nifty50_symbol_token):
            symbol = str(item.get("symbol", "")).strip().lower()
            name = str(item.get("name", "")).strip().lower()
            segment = str(item.get("exch_seg", "")).strip().lower()
            if "nifty 50" in symbol or name == "nifty 50":
                if segment in {"nse", "nse_cm", "nse_index"}:
                    return str(item["token"])
    raise RuntimeError("Configured NIFTY 50 token was not verified in Angel One's instrument master. Refresh the token in .env after checking the latest master.")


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
            raise AngelOneConfigurationError("Missing Angel One environment settings: " + ", ".join(missing))
        api = SmartConnect(api_key=self.settings.angel_api_key)
        totp = pyotp.TOTP(self.settings.angel_totp_secret).now()
        response = api.generateSession(self.settings.angel_client_code, self.settings.angel_pin, totp)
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
        token = _verified_nifty_token()
        result = client.ltpData(self.settings.angel_exchange, self.settings.nifty50_trading_symbol, token)
        if not result or result.get("status") is not True:
            raise RuntimeError((result or {}).get("message", "Unable to fetch NIFTY 50 LTP"))
        return result.get("data", {})

    def get_historical_candles(self, interval: str, from_date: datetime, to_date: datetime) -> list[list[Any]]:
        allowed = {"ONE_MINUTE", "THREE_MINUTE", "FIVE_MINUTE", "TEN_MINUTE", "FIFTEEN_MINUTE", "THIRTY_MINUTE", "ONE_HOUR", "ONE_DAY"}
        if interval not in allowed:
            raise ValueError(f"Unsupported candle interval: {interval}")
        client = self._get_client()
        token = _verified_nifty_token()
        params = {
            "exchange": self.settings.angel_exchange,
            "symboltoken": token,
            "interval": interval,
            "fromdate": from_date.strftime("%Y-%m-%d %H:%M"),
            "todate": to_date.strftime("%Y-%m-%d %H:%M"),
        }
        result = client.getCandleData(params)
        if not result or result.get("status") is not True:
            raise RuntimeError((result or {}).get("message", "Unable to fetch historical candles"))
        return result.get("data") or []
