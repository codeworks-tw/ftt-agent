from datetime import date

from tools.tool_decorator import tool


class GeneralTools:
    @staticmethod
    @tool
    def get_current_time() -> str:
        """
        Get the current date as a string.

        Returns:
            str: Current date in YYYY-MM-DD format
        """
        return str(date.today())