#!/usr/bin/env python3
"""
Simple FTT API Client for token verification and building facilities
"""

import os
from typing import Any, Dict, Optional
from urllib.parse import urljoin

import httpx

from config import config


class FTTAPIClient:
    """Simple client for FTT API endpoints"""

    def __init__(self, base_url: str = config.FTT_API_URL, auth_token: Optional[str] = None):
        """
        Initialize the FTT API client

        Args:
            base_url (str): Base URL for the FTT API server
            auth_token (str, optional): Authentication token
        """
        self.base_url = base_url.rstrip("/")
        self.auth_token = auth_token or os.getenv("FTT_AUTH_TOKEN")
        self.client = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create an HTTP client"""
        if self.client is None:
            self.client = httpx.AsyncClient(timeout=30.0)
        return self.client

    async def _close_client(self):
        """Close the HTTP client"""
        if self.client:
            await self.client.aclose()
            self.client = None

    def _get_headers(self, additional_headers: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """Get default headers with authentication"""
        headers = {"Content-Type": "application/json", "Accept": "application/json"}

        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"

        if additional_headers:
            headers.update(additional_headers)

        return headers

    def set_auth_token(self, token: str):
        """Set or update the authentication token"""
        self.auth_token = token

    async def verify_token(self, token: Optional[str] = None) -> Dict[str, Any]:
        """
        Verify an authentication token

        Args:
            token (str, optional): Token to verify. If not provided, uses the client's token

        Returns:
            dict: Token verification result
        """
        endpoint = "/publish/login/verify"
        token_to_verify = token or self.auth_token

        if not token_to_verify:
            raise ValueError("No token provided for verification")

        headers = {"Content-Type": "application/x-www-form-urlencoded"}
        data = {"token": token_to_verify}

        client = await self._get_client()
        url = urljoin(self.base_url, endpoint)

        try:
            response = await client.post(url=url, data=data, headers=headers)
            response.raise_for_status()
            return response.json() if response.content else {}
        except httpx.HTTPStatusError as e:
            print(f"Token verification failed: {e.response.status_code}")
            raise
        except Exception as e:
            print(f"Token verification error: {e}")
            raise

    async def get_building_facilities(self, building_id: str) -> Dict[str, Any]:
        """
        Get facilities for a specific building

        Args:
            building_id (str): The building ID

        Returns:
            dict: Facilities data for the building
        """
        endpoint = f"/publish/building/backend/building/{building_id}/facility"

        client = await self._get_client()
        url = urljoin(self.base_url, endpoint)
        headers = self._get_headers()

        try:
            response = await client.get(url=url, headers=headers)
            response.raise_for_status()
            return response.json() if response.content else {}
        except httpx.HTTPStatusError as e:
            print(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            print(f"Request failed: {e}")
            raise

    async def get_user_facility_bookings(self, start: str, end: str) -> Dict[str, Any]:
        """
        Get user facility bookings

        Args:
            start (str): The start date, format: YYYY-MM-DD
            end (str): The end date, format: YYYY-MM-DD

        Returns:
            dict: User facility bookings data
        """
        endpoint = f"/publish/building/client/facility_account_bookings?start={start}&end={end}"

        client = await self._get_client()
        url = urljoin(self.base_url, endpoint)
        headers = self._get_headers()

        try:
            response = await client.get(url=url, headers=headers)
            response.raise_for_status()
            return response.json() if response.content else {}
        except httpx.HTTPStatusError as e:
            print(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            print(f"Request failed: {e}")
            raise

    async def check_building_facility_dailybooking(self, building_id: str, facility_id: str, date: str) -> Dict[str, Any]:
        """
        Get daily bookings for a specific building facility on a specific date

        Args:
            building_id (str): The building ID
            facility_id (str): The facility ID
            date (str): The date to check, format: YYYY-MM-DD

        Returns:
            dict: Daily bookings data for the building facility
        """

        endpoint = f"/publish/building/backend/building/{building_id}/facility/{facility_id}/dailybookings/{date}"

        client = await self._get_client()
        url = urljoin(self.base_url, endpoint)
        headers = self._get_headers()

        try:
            response = await client.get(url=url, headers=headers)
            response.raise_for_status()
            return response.json() if response.content else {}
        except httpx.HTTPStatusError as e:
            print(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            print(f"Request failed: {e}")
            raise

    async def add_or_remove_facility_booking(
        self, building_id: str, facility_id: str, user_id: str, house_id: str, dts: list[str], operation: str
    ) -> Dict[str, Any]:
        """
        Add or remove a facility booking

        Args:
            building_id (str): The building ID
            facility_id (str): The facility ID
            user_id (str): The user ID
            house_id (str): The house ID
            dts (list[str]): The list of dates to add or remove, format: YYYY-MM-DDTHH:mm:ss.000, for example, 2025-09-02T09:00:00.000
            operation (str): The operation to perform, "add" or "remove"

        Returns:
            dict: Booking update result
        """

        endpoint = f"/publish/building/backend/building/{building_id}/facility/{facility_id}/bookings"

        client = await self._get_client()
        url = urljoin(self.base_url, endpoint)
        headers = self._get_headers()

        paylod = {"account_id": user_id, "house_id": house_id, "dts": dts, "operation": operation}

        try:
            response = await client.post(url=url, headers=headers, json=paylod)
            response.raise_for_status()
            return response.json() if response.content else {}
        except httpx.HTTPStatusError as e:
            print(f"HTTP error {e.response.status_code}: {e.response.text}")
            raise
        except Exception as e:
            print(f"Request failed: {e}")
            raise


ftt_api_client = FTTAPIClient()
