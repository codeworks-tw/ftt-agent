#!/usr/bin/env python3
"""
Simple FTT Tools for token verification and building facilities
"""

from typing import Any

from client.ftt_api_client import ftt_api_client

from .tool_decorator import tool


class FTTTools:
    """Simple tools for FTT API endpoints"""

    @staticmethod
    async def verify_token(token: str) -> dict[str, Any]:
        """
        Verify a user's authentication token.

        Args:
            token (str): The authentication token to verify.

        Returns:
            dict: Token verification result with user information.
        """

        try:
            verification_result = await ftt_api_client.verify_token(token)
            ftt_api_client.set_auth_token(token)

            return {
                "valid": True,
                "user_info": verification_result,
                "message": "Token verified successfully"
            }

        except Exception as e:
            print(f"Error verifying token: {e}")
            return {
                "valid": False,
                "error": f"Token verification failed: {str(e)}"
            }

    @staticmethod
    @tool
    async def get_building_facilities(building_id: str) -> dict[str, Any]:
        """
        Get facilities for a specific building.

        Args:
            building_id (str): The building ID

        Returns:
            dict: Facilities data for the building.
        """

        try:
            facilities_data = await ftt_api_client.get_building_facilities(
                building_id)
            return {
                "success": True,
                "building_id": building_id,
                "facilities": facilities_data,
                "message": "Facilities retrieved successfully",
            }

        except Exception as e:
            print(f"Error fetching facilities: {e}")
            return {
                "success": False,
                "building_id": building_id,
                "error": f"Failed to fetch facilities: {str(e)}",
            }

    @staticmethod
    @tool
    async def get_user_facility_bookings(start: str,
                                         end: str) -> dict[str, Any]:
        """
        Get user facility bookings

        Args:
            start (str): The start date, format: YYYY-MM-DD
            end (str): The end date, format: YYYY-MM-DD

        Returns:
            dict: User facility bookings data
        """
        try:
            user_facility_bookings_data = await ftt_api_client.get_user_facility_bookings(
                start, end)
            return {
                "success": True,
                "start": start,
                "end": end,
                "user_facility_bookings": user_facility_bookings_data,
                "message": "User facility bookings retrieved successfully",
            }

        except Exception as e:
            print(f"Error fetching user facility bookings: {e}")
            return {
                "success": False,
                "start": start,
                "end": end,
                "error": f"Failed to fetch user facility bookings: {str(e)}",
            }

    @staticmethod
    async def check_building_facility_dailybooking(
            building_id: str, facility_id: str, date: str) -> dict[str, Any]:
        """
        Check if a building facility is booked on a specific date.
        """
        try:
            daily_booking_data = await ftt_api_client.check_building_facility_dailybooking(
                building_id, facility_id, date)
            return {
                "success": True,
                "building_id": building_id,
                "facility_id": facility_id,
                "date": date,
                "daily_booking": daily_booking_data,
                "message": "Daily booking retrieved successfully",
            }
        except Exception as e:
            print(f"Error checking daily booking: {e}")
            return {
                "success": False,
                "building_id": building_id,
                "error": f"Failed to check daily booking: {str(e)}",
            }

    @staticmethod
    @tool
    async def add_or_remove_facility_booking(user_id: str, building_id: str,
                                             facility_id: str, house_id: str,
                                             time_slots: list[str],
                                             operation: str) -> dict[str, Any]:
        """
        Add or remove a facility booking

        Args:
            user_id (str): The user ID
            building_id (str): The building ID
            facility_id (str): The facility ID
            house_id (str): The house ID
            time_slots (list[str]): The list of time slots, The list of dates to add or remove, format: YYYY-MM-DDTHH:mm:ss.000, for example, 2025-09-02T09:00:00.000
            operation (str): The operation to perform, "add" or "remove"

        Returns:
            dict: Add or remove facility booking result.
        """
        try:
            add_or_remove_facility_booking_data = await ftt_api_client.add_or_remove_facility_booking(
                building_id, facility_id, user_id, house_id, time_slots,
                operation)
            return {
                "success": True,
                "user_id": user_id,
                "building_id": building_id,
                "facility_id": facility_id,
                "time_slots": time_slots,
                "add_or_remove_facility_booking":
                add_or_remove_facility_booking_data,
                "message": "Facility booking added or removed successfully",
            }
        except Exception as e:
            print(f"Error adding or removing facility booking: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "building_id": building_id,
                "facility_id": facility_id,
                "time_slots": time_slots,
                "error": f"Failed to add or remove facility booking: {str(e)}",
            }
