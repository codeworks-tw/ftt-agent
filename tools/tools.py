#!/usr/bin/env python3
"""
Tools module for defining and managing available tools
"""

import asyncio
import inspect

from tools.ftt_tools import FTTTools
from tools.general_tools import GeneralTools


class ToolRegistry:
    """Registry for managing available tools"""

    def __init__(self):
        self.tools: dict[str, callable] = {}
        self.register_default_tools()

    def register_default_tools(self):
        """Register default tools using reflection"""
        # Define tool classes and their methods to register
        tool_classes = [GeneralTools, FTTTools]
        # Register only methods with @tool annotation
        for tool_class in tool_classes:
            self.register_tool_class(tool_class)

    def register_tool_class(self, tool_class: type):
        """
        Register only static methods with @tool annotation from a tool class

        Args:
            tool_class: The class containing tool methods
        """
        for method_name, method in inspect.getmembers(tool_class,
                                                      inspect.isfunction):
            # Only register methods that have the @tool decorator
            if hasattr(method, "_is_tool") and method._is_tool:
                self.register_tool(method_name, method)

    def register_tool(self, tool_name: str, tool_function: callable):
        """
        Register a tool function

        Args:
            tool_function: The function to register as a tool
            tool_name: Optional custom name for the tool (defaults to function name)
        """
        if tool_name is None:
            tool_name = tool_function.__name__

        self.tools[tool_name] = tool_function
        print(f"Registered tool: {tool_name}")

    def register_tools_batch(self, tools_dict: dict[str, callable]):
        """
        Register multiple tools at once

        Args:
            tools_dict: Dictionary mapping tool names to functions
        """
        for tool_name, tool_function in tools_dict.items():
            self.register_tool(tool_function, tool_name)

    def get_tools(self) -> list[callable]:
        """Get list of registered tools"""
        return list(self.tools.values())

    def get_tool_names(self) -> list[str]:
        """Get list of registered tool names"""
        return list(self.tools.keys())

    def has_tool(self, tool_name: str) -> bool:
        """Check if a tool is registered"""
        return tool_name in self.tools

    def execute_tool(self, tool_name: str, tool_args: dict):
        """
        Execute a tool with the given arguments

        Args:
            tool_name (str): Name of the tool to execute
            tool_args (dict): Arguments for the tool

        Returns:
            The result of the tool execution
        """
        if not self.has_tool(tool_name):
            raise ValueError(f"Unknown tool: {tool_name}")

        tool_function = self.tools[tool_name]

        # Get function signature for validation
        sig = inspect.signature(tool_function)
        params = sig.parameters

        # Validate and convert arguments based on function signature
        validated_args = {}
        for param_name, param in params.items():
            if param_name in tool_args:
                value = tool_args[param_name]
                # Convert to expected type if possible
                if param.annotation != inspect.Parameter.empty:
                    try:
                        validated_args[param_name] = param.annotation(value)
                    except (ValueError, TypeError):
                        raise ValueError(
                            f"Invalid argument type for {param_name}: expected {param.annotation.__name__}"
                        )
                else:
                    validated_args[param_name] = value
            elif param.default == inspect.Parameter.empty:
                raise ValueError(f"Missing required argument: {param_name}")

        # Execute the tool with validated arguments
        return tool_function(**validated_args)

    async def execute_tool_async(self, tool_name: str, tool_args: dict):
        """
        Execute a tool asynchronously with the given arguments

        Args:
            tool_name (str): Name of the tool to execute
            tool_args (dict): Arguments for the tool

        Returns:
            The result of the tool execution
        """
        if not self.has_tool(tool_name):
            raise ValueError(f"Unknown tool: {tool_name}")

        tool_function = self.tools[tool_name]

        # Get function signature for validation
        sig = inspect.signature(tool_function)
        params = sig.parameters

        # Validate and convert arguments based on function signature
        validated_args = {}
        for param_name, param in params.items():
            if param_name in tool_args:
                value = tool_args[param_name]
                # Convert to expected type if possible
                if param.annotation != inspect.Parameter.empty:
                    try:
                        validated_args[param_name] = param.annotation(value)
                    except (ValueError, TypeError):
                        raise ValueError(
                            f"Invalid argument type for {param_name}: expected {param.annotation.__name__}"
                        )
                else:
                    validated_args[param_name] = value
            elif param.default == inspect.Parameter.empty:
                raise ValueError(f"Missing required argument: {param_name}")

        # Check if the function is async
        if asyncio.iscoroutinefunction(tool_function):
            # Execute async tool
            return await tool_function(**validated_args)
        else:
            # Execute sync tool in a thread pool to avoid blocking
            import concurrent.futures
            loop = asyncio.get_event_loop()
            with concurrent.futures.ThreadPoolExecutor() as executor:
                return await loop.run_in_executor(executor, tool_function,
                                                  **validated_args)

    def list_tools(self) -> dict[str, str]:
        """
        list all registered tools with their descriptions

        Returns:
            Dictionary mapping tool names to their docstrings
        """
        tool_info = {}
        for tool_name, tool_function in self.tools.items():
            doc = tool_function.__doc__ or "No description available"
            # Extract first line of docstring
            description = doc.strip().split("\n")[0]
            tool_info[tool_name] = description
        return tool_info

tool_registry = ToolRegistry()
